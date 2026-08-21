import gradio as gr
import sys
import os
from pathlib import Path

# Ensure the backend directory is in the Python path
BACKEND_DIR = Path(__file__).resolve().parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

# Import the FastAPI app from the backend
from main import app as fastapi_app

# Create a dummy Gradio interface
# Hugging Face Spaces Gradio SDK expects a Gradio app to launch.
# We mount this dummy app onto our real FastAPI backend.
with gr.Blocks() as demo:
    gr.Markdown("# DocuQuery API Backend")
    gr.Markdown("This Hugging Face Space is hosting the FastAPI backend for DocuQuery.")
    gr.Markdown("The frontend is hosted separately on Vercel.")
    gr.Markdown("API is running and ready to receive requests!")

# Mount the Gradio app onto the FastAPI app
# We mount it at /gradio so that the root "/" and all "/api/*" routes are 
# handled directly by our FastAPI backend.
app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")

# Hugging Face Spaces automatically runs Uvicorn on the `app` object if found in app.py.
