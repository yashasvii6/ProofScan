# ProofScan

Scan an Indian product label. Get a plain-language flashcard, and an honest account of what could not be checked.

## Run it on your computer
    pip install -r requirements.txt
    streamlit run app.py

## Test it
    pip install pytest
    python -m pytest tests

## Where things live
- `app.py`: the screens and the textile themes
- `engine.py`: reading the ingredient list, matching, verdict rules (no AI decides anything)
- `ingredients.json`: the ingredient knowledge base; every entry has empty `sources` ready to fill

## Deploy (free)
Push this folder to GitHub, then create an app on Streamlit Community Cloud pointing at `app.py`.
