"""
Dataset download helper — Provides links and instructions for
downloading public traffic/accident video datasets for testing.

Usage:
    python download_datasets.py
"""

DATASETS = [
    {
        "name": "UCF Crime Dataset (Accident subset)",
        "description": "Real-world accident CCTV footage from the UCF anomaly detection dataset. Contains labeled accident videos.",
        "url": "https://www.crcv.ucf.edu/projects/real-world/",
        "format": ".mp4",
        "size": "~1.5 GB (full), ~200 MB (accident subset)",
        "instructions": [
            "Visit the URL above",
            "Download the 'Anomaly Detection Dataset'",
            "Extract and use videos from the 'Accident' folder",
            "Place .mp4 files in: backend/data/sample_videos/",
        ],
    },
    {
        "name": "AI City Challenge Dataset",
        "description": "Traffic camera footage from the NVIDIA AI City Challenge. High-quality intersection and highway videos.",
        "url": "https://www.aicitychallenge.org/",
        "format": ".mp4, .avi",
        "size": "Varies by track (5-50 GB)",
        "instructions": [
            "Register at the AI City Challenge website",
            "Request access to Track 4 (anomaly detection) or Track 1 (traffic flow)",
            "Download the video files",
            "Place in: backend/data/sample_videos/",
        ],
    },
    {
        "name": "Kaggle — Road Accident Dataset",
        "description": "Curated accident videos and dashcam footage from Kaggle.",
        "url": "https://www.kaggle.com/datasets/ckay16/accident-detection-from-cctv-footage",
        "format": ".mp4, .avi",
        "size": "~500 MB",
        "instructions": [
            "Visit the Kaggle page (requires free account)",
            "Click 'Download' to get the dataset",
            "Extract and place videos in: backend/data/sample_videos/",
        ],
    },
    {
        "name": "Kaggle — Car Crash Dataset",
        "description": "Dashcam footage of car accidents for detection training.",
        "url": "https://www.kaggle.com/datasets/gz0101/car-crash-dataset",
        "format": ".mp4",
        "size": "~300 MB",
        "instructions": [
            "Download from Kaggle",
            "Extract videos into: backend/data/sample_videos/",
        ],
    },
    {
        "name": "YouTube Traffic Cam Streams (for RTSP testing)",
        "description": "Free live traffic camera streams for real-time testing. Search for 'live traffic camera' on YouTube.",
        "url": "https://www.youtube.com/results?search_query=live+traffic+camera",
        "format": "RTSP / Stream",
        "size": "N/A (live)",
        "instructions": [
            "Find a live traffic camera stream on YouTube",
            "Use a tool like yt-dlp to get the stream URL",
            "Or download a segment: yt-dlp -f best --download-sections '*0-60' <URL> -o test.mp4",
            "Place downloaded videos in: backend/data/sample_videos/",
        ],
    },
    {
        "name": "Pexels / Pixabay Free Traffic Videos",
        "description": "Free-to-use traffic intersection and highway footage (no accidents, but good for detection testing).",
        "url": "https://www.pexels.com/search/videos/traffic/",
        "format": ".mp4",
        "size": "10-100 MB each",
        "instructions": [
            "Visit Pexels or Pixabay",
            "Search for 'traffic', 'highway', 'intersection'",
            "Download videos in HD or 4K",
            "Place in: backend/data/sample_videos/",
        ],
    },
]


def print_datasets():
    """Print all available datasets with download instructions."""
    print("=" * 70)
    print("  🎥 Traffic & Accident Video Datasets for Testing")
    print("=" * 70)
    print()
    print("  Place downloaded videos in:  backend/data/sample_videos/")
    print("  Then upload via the dashboard or run:")
    print("    POST http://localhost:8000/api/video/upload")
    print()

    for i, ds in enumerate(DATASETS, 1):
        print(f"  {'─' * 66}")
        print(f"  {i}. {ds['name']}")
        print(f"     {ds['description']}")
        print(f"     URL:    {ds['url']}")
        print(f"     Format: {ds['format']}  |  Size: {ds['size']}")
        print(f"     Steps:")
        for step in ds["instructions"]:
            print(f"       → {step}")
        print()

    print(f"  {'─' * 66}")
    print()
    print("  💡 TIP: For quick testing without downloading datasets, run:")
    print("     python demo_data.py seed 100")
    print("     This seeds the database with 100 realistic synthetic incidents")
    print("     so you can test the dashboard, charts, and reports immediately.")
    print()
    print("  💡 TIP: To test the full agent pipeline with simulated events:")
    print("     python demo_data.py simulate")
    print("     This pushes events through Detection → Classification → Severity → Alert")
    print()


if __name__ == "__main__":
    print_datasets()
