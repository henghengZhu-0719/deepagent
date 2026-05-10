import os
import sys
import tempfile
import json
import shutil
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

# 用 importlib 直接加载，绕过 __init__.py 的损坏依赖
import importlib.util

_this_dir = os.path.dirname(os.path.abspath(__file__))
_memory_dir = os.path.join(_this_dir, "deepagent", "memory")
if _memory_dir not in sys.path:
    sys.path.insert(0, _this_dir)

base_spec = importlib.util.spec_from_file_location(
    "deepagent.memory.base", os.path.join(_memory_dir, "base.py")
)
base_mod = importlib.util.module_from_spec(base_spec)
base_spec.loader.exec_module(base_mod)
MemoryItem = base_mod.MemoryItem
MemoryConfig = base_mod.MemoryConfig

parsing_spec = importlib.util.spec_from_file_location(
    "deepagent.memory.types.parsing", os.path.join(_memory_dir, "types", "parsing.py")
)
parsing_mod = importlib.util.module_from_spec(parsing_spec)
parsing_spec.loader.exec_module(parsing_mod)
ParsingMemory = parsing_mod.ParsingMemory


def test_parsing_memory():
    # 使用独立的测试集合，避免维度冲突
    collection = "test_parsing_memory_v2"
    os.environ["QDRANT_COLLECTION"] = collection

    # 先删掉可能存在的旧集合，确保维度正确重建
    from qdrant_client import QdrantClient
    qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
    _clean_client = QdrantClient(url=qdrant_url, timeout=30)
    try:
        _clean_client.delete_collection(collection_name=collection)
        print(f"🧹 删除了旧集合 {collection}")
    except Exception:
        pass
    _clean_client.close()

    temp_dir = tempfile.mkdtemp()
    config = MemoryConfig()
    config.storage_path = temp_dir

    print(f"🗄️  SQLite: {temp_dir}/memory.db")
    print(f"🔍  Qdrant: {os.getenv('QDRANT_URL', 'http://localhost:6333')}")
    print(f"📚  Collection: {os.getenv('QDRANT_COLLECTION')}")
    print(f"🧠  Embedding: {os.getenv('EMBED_MODEL_TYPE')} / {os.getenv('EMBED_MODEL_NAME')}")

    pm = ParsingMemory(config)

    assert pm.parses == []
    assert pm.doc_store is not None
    assert pm.vector_store is not None
    print("✅ 初始化通过")

    # ── 添加一条解析规则 ──
    item1 = MemoryItem(
        id="rule_001",
        content="使用 XPath 提取文章标题",
        memory_type="parsing",
        user_id="user123",
        timestamp=datetime.now(),
        importance=0.9,
        metadata={
            "url": "https://news.example.com/article/1",
            "domain": "news.example.com",
            "rule_type": "xpath",
            "description": "使用 XPath 提取文章标题",
            "parse_rule": json.dumps({"xpath": "//h1"}),
            "tags": ["news", "xpath"],
            "success_count": 0,
            "failure_count": 0,
            "session_id": "session_news",
        },
    )
    added_id = pm.add(item1)
    assert added_id == "rule_001"
    assert len(pm.parses) == 1
    print("✅ 添加规则通过")

    # ── 再添加一条 ──
    item2 = MemoryItem(
        id="rule_002",
        content="CSS选择器提取评论",
        memory_type="parsing",
        user_id="user123",
        timestamp=datetime.now(),
        importance=0.5,
        metadata={
            "url": "https://blog.example.com/post",
            "domain": "blog.example.com",
            "rule_type": "css",
            "description": "CSS选择器提取评论",
            "parse_rule": json.dumps({"css": ".comment"}),
            "tags": ["blog", "css"],
        },
    )
    pm.add(item2)
    print("✅ 添加第二条规则通过")

    # ── 查 SQLite ──
    doc = pm.doc_store.get_memory("rule_001")
    assert doc is not None
    print(f"\n📦 SQLite 中的记录:")
    print(f"   id:        {doc['memory_id']}")
    print(f"   content:   {doc['content']}")
    print(f"   type:      {doc['memory_type']}")
    print(f"   properties:")
    for k, v in doc['properties'].items():
        print(f"     {k}: {v}")

    # ── 查 Qdrant ──
    client = QdrantClient(url=qdrant_url, timeout=30)
    try:
        collection_info = client.get_collection(collection_name=collection)
        print(f"\n🔍 Qdrant 集合 '{collection}' 状态:")
        print(f"   points_count:          {collection_info.points_count}")
        print(f"   indexed_vectors_count: {collection_info.indexed_vectors_count}")
        print(f"   vector_size:           {collection_info.config.params.vectors.size}")
        print(f"   distance:              {collection_info.config.params.vectors.distance}")
    except Exception as e:
        print(f"\n⚠️  读取 Qdrant 集合信息失败: {e}")
        client = None

    if client:
        from qdrant_client.http import models
        scroll_result = client.scroll(
            collection_name=collection,
            limit=10,
            with_payload=True,
            with_vectors=False,
        )
        points = scroll_result[0]
        print(f"\n📦 Qdrant 中的记录 ({len(points)} 条):")
        for pt in points:
            vector_preview = "..."
            print(f"\n   id: {pt.id}")
            for k, v in pt.payload.items():
                if k == "content":
                    v = str(v)[:50] + "..." if len(str(v)) > 50 else v
                print(f"     {k}: {v}")

        scroll_by_id = client.scroll(
            collection_name=collection,
            limit=10,
            with_payload=True,
            with_vectors=False,
            scroll_filter=models.Filter(
                must=[models.FieldCondition(key="memory_id", match=models.MatchValue(value="rule_001"))]
            ),
        )
        points_by_id = scroll_by_id[0]
        print(f"\n🎯 按 memory_id='rule_001' 过滤查询 ({len(points_by_id)} 条):")
        for pt in points_by_id:
            print(f"   id:        {pt.id}")
            print(f"   memory_id: {pt.payload.get('memory_id')}")
            print(f"   url:       {pt.payload.get('url')}")
            print(f"   domain:    {pt.payload.get('domain')}")
            print(f"   rule_type: {pt.payload.get('rule_type')}")

    # ── 清空清理 ──
    # pm.clear()
    # shutil.rmtree(temp_dir, ignore_errors=True)

    print("\n✅ 测试完成！数据已通过真实 embedding 模型写入 Qdrant")


if __name__ == "__main__":
    test_parsing_memory()
