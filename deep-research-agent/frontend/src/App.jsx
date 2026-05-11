import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './App.css';

const TOOL_ICONS = {
  tavily_search: '🔍',
  think_tool: '🧠',
  write_todos: '📋',
  write_file: '📝',
  task: '⚡',
  read_file: '📖',
};

function getToolIcon(name) {
  return TOOL_ICONS[name] || '🔧';
}

function formatToolName(name) {
  const map = {
    tavily_search: '搜索',
    think_tool: '思考分析',
    write_todos: '创建待办',
    write_file: '写入文件',
    task: '执行任务',
    read_file: '读取文件',
  };
  return map[name] || name;
}

function parseSegments(text) {
  if (!text) return [];
  const segments = [];
  const regex = /(\[工具:\s*(.*?)\]\n输入:\s*(.*?)\nagent:\s*(.*?)\n\n|\[工具完成:\s*(.*?)\]\nagent:\s*(.*?)\n\n)/g;
  let lastIndex = 0;
  let match;
  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ type: 'text', content: text.slice(lastIndex, match.index) });
    }
    if (match[2]) {
      let input = match[3];
      try { input = JSON.parse(input); } catch {}
      segments.push({ type: 'tool_start', name: match[2], input, agent: match[4] });
    } else if (match[5]) {
      segments.push({ type: 'tool_end', name: match[5], agent: match[6] });
    }
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < text.length) {
    segments.push({ type: 'text', content: text.slice(lastIndex) });
  }
  return segments;
}

function ToolCallCard({ name, input, complete, agent }) {
  const icon = getToolIcon(name);
  const label = formatToolName(name);
  return (
    <div className={`tool-call ${complete ? 'complete' : 'running'} ${agent === 'subagent' ? 'subagent' : ''}`}>
      <div className="tool-call-header">
        <span className="tool-call-icon">{icon}</span>
        <span className="tool-call-name">{label}</span>
        {agent === 'subagent' && <span className="agent-badge">子Agent</span>}
        {complete ? (
          <span className="tool-call-status">✓ 完成</span>
        ) : (
          <span className="tool-call-status running">
            <span className="tool-spinner" />
            进行中
          </span>
        )}
      </div>
      {input && typeof input === 'string' && (
        <div className="tool-call-input">{input}</div>
      )}
      {input && typeof input === 'object' && (
        <div className="tool-call-input">
          {Object.entries(input).map(([k, v]) => (
            <div key={k} className="tool-call-param">
              <span className="tool-call-param-key">{k}: </span>
              <span className="tool-call-param-value">{typeof v === 'string' ? v : JSON.stringify(v)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function App() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: '你好！有什么我可以帮你研究的？' }
  ]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const containerRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    containerRef.current?.scrollTo({ top: containerRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (!streaming) inputRef.current?.focus();
  }, [streaming]);

  const send = async () => {
    const text = input.trim();
    if (!text || streaming) return;

    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    setStreaming(true);

    const botIndex = Date.now();
    setMessages(prev => [...prev, { role: 'assistant', content: '', id: botIndex, loading: true }]);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let full = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        full += decoder.decode(value, { stream: true });
        setMessages(prev => prev.map(m =>
          m.id === botIndex ? { ...m, content: full, loading: false } : m
        ));
      }
    } catch {
      setMessages(prev => prev.map(m =>
        m.id === botIndex ? { ...m, content: '请求失败，请检查网络或后端服务。', loading: false } : m
      ));
    } finally {
      setStreaming(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Deep Research</h1>
        <p className="subtitle">深度研究助手</p>
      </header>

      <main className="chat" ref={containerRef}>
        {messages.map((msg, i) => (
          <div key={i} className={`msg ${msg.role}`}>
            <div className="bubble">
              {msg.loading ? (
                <span className="typing">
                  <span /><span /><span />
                </span>
              ) : msg.role === 'assistant' ? (
                <AssistantContent content={msg.content} />
              ) : (
                msg.content
              )}
            </div>
          </div>
        ))}
      </main>

      <footer className="input-area">
        <div className="input-row">
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="输入你的问题…"
            rows={1}
            disabled={streaming}
          />
          <button className="send" onClick={send} disabled={streaming || !input.trim()}>
            ↑
          </button>
        </div>
      </footer>
    </div>
  );
}

function AssistantContent({ content }) {
  const segments = parseSegments(content);
  if (!segments.length) {
    return <span className="empty">思考中…</span>;
  }

  const merged = [];
  const activeTools = {};

  for (const seg of segments) {
    if (seg.type === 'tool_start') {
      const entry = { type: 'tool', name: seg.name, input: seg.input, agent: seg.agent, complete: false };
      activeTools[seg.name] = entry;
      merged.push(entry);
    } else if (seg.type === 'tool_end') {
      if (activeTools[seg.name]) {
        activeTools[seg.name].complete = true;
        delete activeTools[seg.name];
      }
    } else {
      merged.push(seg);
    }
  }

  return (
    <div className="assistant-content">
      {merged.map((seg, i) => {
        if (seg.type === 'text') {
          if (!seg.content.trim()) return null;
          return (
            <div key={i} className="seg-text">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {seg.content}
              </ReactMarkdown>
            </div>
          );
        }
        if (seg.type === 'tool') {
          return <ToolCallCard key={i} name={seg.name} input={seg.input} complete={seg.complete} agent={seg.agent} />;
        }
        return null;
      })}
    </div>
  );
}

export default App;
