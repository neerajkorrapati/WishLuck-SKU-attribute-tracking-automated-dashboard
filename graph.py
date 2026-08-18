"""
graph.py - LangGraph Multi-Stage Execution Workflow
"""
from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from search_engine import ReverseImageSearchEngine
from media_extractor import MediaExtractor
from verifier import VisualVerifier
from config import MediaItem

class WorkflowState(TypedDict):
    seed_image_url: str
    discovered_urls: List[str]
    raw_media: List[MediaItem]
    deduped_media: List[MediaItem]
    verified_media: List[MediaItem]

searcher = ReverseImageSearchEngine()
extractor = MediaExtractor()
verifier = VisualVerifier()

def node_search(state: WorkflowState):
    results = searcher.search_by_image_url(state["seed_image_url"])
    return {"discovered_urls": results.discovered_urls}

def node_extract(state: WorkflowState):
    media = extractor.extract_all(state["discovered_urls"])
    return {"raw_media": media}

def node_deduplicate(state: WorkflowState):
    deduped = verifier.deduplicate_media(state["raw_media"])
    return {"deduped_media": deduped}

def node_verify(state: WorkflowState):
    verified = []
    seed_bytes = verifier.download_image_bytes(state["seed_image_url"])
    for item in state["deduped_media"]:
        if item.media_type == "video":
            verified.append(item)
            continue
        candidate_bytes = verifier.download_image_bytes(item.url)
        is_match, _ = verifier.verify_product_match(seed_bytes, candidate_bytes)
        if is_match:
            item.is_verified = True
            verified.append(item)
    return {"verified_media": verified}

builder = StateGraph(WorkflowState)
builder.add_node("search", node_search)
builder.add_node("extract", node_extract)
builder.add_node("deduplicate", node_deduplicate)
builder.add_node("verify", node_verify)

builder.set_entry_point("search")
builder.add_edge("search", "extract")
builder.add_edge("extract", "deduplicate")
builder.add_edge("deduplicate", "verify")
builder.add_edge("verify", END)

creative_pipeline = builder.compile()