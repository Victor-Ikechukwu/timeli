# TIMELI Research Group website

A Streamlit site with five pages: Home, Research, Publications, Awards and People.

## Run it on your computer

```
pip install -r requirements.txt
streamlit run app.py
```

## Put it on Streamlit Community Cloud

1. On github.com, create a repository, for example `timeli-website`.
2. Upload everything in this folder, including the `.streamlit` folder. `app.py` must sit at the top level.
3. Sign in at share.streamlit.io with GitHub and choose **Create app**.
4. Pick the repository, the branch `main` and the file `app.py`.
5. Under **Advanced settings**, choose Python 3.12.
6. Choose an address, for example `timeli.streamlit.app` if it is free, and select **Deploy**.

Later changes pushed to GitHub appear on the site automatically.

## Update the content

| To change | Edit |
|---|---|
| Publications, citation counts | `data/publications.json` |
| Awards, talks, current work, metrics, links | `data/profile.json` |
| Logo files | `assets/` |
| Colours and font | `.streamlit/config.toml` |

`area` must match one of the names in `AREAS` near the top of `app.py`. Totals and charts update themselves. When you change
citation counts, change the "as of" dates in `profile.json` too.
