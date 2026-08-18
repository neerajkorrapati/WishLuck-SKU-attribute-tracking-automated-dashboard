"""
app.py - Streamlit Frontend Workspace
"""
import streamlit as st
from graph import creative_pipeline

st.set_page_config(page_title="Wishluck Creative Aggregator", layout="wide")
st.title("🎯 SKU Creative Discovery & Aggregation Tool")
st.caption("Powered by SerpApi, Playwright, yt-dlp, and Gemini Vision API")

with st.sidebar:
    st.header("Input SKU Details")
    seed_url = st.text_input("Seed Product Image URL", placeholder="https://example.com/product.jpg")
    run_btn = st.button("Start Discovery Process", type="primary")

if run_btn and seed_url:
    with st.status("Executing discovery pipeline...", expanded=True) as status:
        st.write("🔍 Running reverse visual lookup on Google Lens...")
        initial_state = {
            "seed_image_url": seed_url,
            "discovered_urls": [],
            "raw_media": [],
            "deduped_media": [],
            "verified_media": []
        }
        
        final_state = creative_pipeline.invoke(initial_state)
        status.update(label="Creative discovery finished!", state="complete", expanded=False)

    st.subheader(f"Results for SKU: {len(final_state['verified_media'])} Verified Assets Found")
    
    tabs = st.tabs(["📸 Images", "🎥 Videos", "🔗 Discovered URLs"])
    
    with tabs[0]:
        images = [m for m in final_state["verified_media"] if m.media_type == "image"]
        cols = st.columns(3)
        for idx, img in enumerate(images):
            with cols[idx % 3]:
                st.image(img.url, use_column_width=True, caption=f"Source: {img.source_domain}")

    with tabs[1]:
        videos = [m for m in final_state["verified_media"] if m.media_type == "video"]
        if videos:
            cols = st.columns(2)
            for idx, vid in enumerate(videos):
                with cols[idx % 2]:
                    st.video(vid.url)
                    st.caption(f"Source: {vid.source_domain}")
        else:
            st.info("No direct video streams extracted for this SKU.")

    with tabs[2]:
        for url in final_state["discovered_urls"]:
            st.markdown(f"- [{url}]({url})")