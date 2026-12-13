"""TIMELI Research Group website. Content lives in data/*.json, so most updates need no code."""
import json
import re
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
INK, MUTED, TEAL, RULE = "#12262B", "#4A6167", "#0E6B72", "#CBD7D8"
LEAD = "Agughasi V. I."

st.set_page_config(page_title="TIMELI Research Group", page_icon=str(ASSETS / "timeli_icon.png"), layout="wide")


@st.cache_data
def load(name, mtime):  # mtime is part of the cache key, so an edited file is re-read
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def read(name):
    return load(name, (ROOT / "data" / name).stat().st_mtime)


PUBS, PROFILE = read("publications.json"), read("profile.json")
METRICS = PROFILE["metrics"]
AREAS = ["Chest and lungs", "Heart", "Eye", "Breast", "Blood",
         "Vision beyond the clinic", "Language and source code", "Networks"]

st.html("""<style>
.block-container{max-width:1080px;padding-top:5.5rem;padding-bottom:4rem}
h1{font-size:clamp(2.1rem,5vw,3.3rem)!important;line-height:1.08!important;letter-spacing:-.015em;max-width:19ch;text-wrap:balance}
h2{font-size:1.65rem!important;margin-top:1.6rem}
.lead{font-size:1.22rem;line-height:1.55;max-width:62ch;color:#12262B;margin:0}
.note{color:#4A6167;font-size:.92rem;line-height:1.5;max-width:75ch}
.nums{display:flex;flex-wrap:wrap;gap:1.2rem 3rem;border-top:2px solid #12262B;padding-top:1rem;margin-top:1.4rem}
.nums b{display:block;font-size:2rem;font-weight:600;line-height:1.1}
.nums span{color:#4A6167;font-size:.95rem}
.row{display:grid;grid-template-columns:9.5rem 1fr;gap:.2rem 1.6rem;border-top:1px solid #CBD7D8;padding:.95rem 0}
.row .k{color:#4A6167;font-size:.95rem;font-variant-numeric:tabular-nums}
.row .t{font-weight:600;font-size:1.08rem;line-height:1.35;max-width:68ch}
.row .d{color:#33494F;line-height:1.5;margin-top:.25rem;max-width:70ch}
.row a{color:#0E6B72;text-underline-offset:3px}
.tag{font-weight:600;color:#12262B}
.me{font-weight:600;color:#12262B}
@media(max-width:640px){.row{grid-template-columns:1fr}.block-container{padding-left:1.1rem;padding-right:1.1rem}}
</style>""")


def rows(items):
    """Ruled list. Each item is (left label, title html, detail html)."""
    st.html("".join(f'<div class="row"><div class="k">{k}</div><div><div class="t">{t}</div>'
                    f'<div class="d">{d}</div></div></div>' for k, t, d in items))


def lead(text):
    st.html(f'<p class="lead">{text}</p>')


def note(text):
    st.html(f'<p class="note">{text}</p>')


def chart(fig, height, key):
    fig.update_layout(height=height, margin=dict(l=0, r=10, t=10, b=0), showlegend=False,
                      paper_bgcolor="white", plot_bgcolor="white", dragmode=False,
                      font=dict(family="Barlow, sans-serif", size=15, color=INK),
                      hoverlabel=dict(bgcolor="white", bordercolor=RULE, font=dict(color=INK, size=14), align="left"))
    fig.update_xaxes(fixedrange=True, automargin=True)
    fig.update_yaxes(fixedrange=True)
    st.plotly_chart(fig, width="stretch", theme=None, key=key, config={"displayModeBar": False})


def short(title):
    return title if len(title) <= 46 else title[:45].rsplit(" ", 1)[0] + "…"


def wrap(text, n=48):
    out, line = [], ""
    for word in text.split():
        if len(line) + len(word) > n:
            out.append(line.strip())
            line = ""
        line += word + " "
    return "<br>".join(out + [line.strip()])


def output_by_year():
    years = list(range(min(p["year"] for p in PUBS), max(p["year"] for p in PUBS) + 1))
    counts = [sum(p["year"] == y for p in PUBS) for y in years]
    fig = go.Figure(go.Bar(x=[str(y) for y in years], y=counts, marker=dict(color=TEAL, cornerradius=4), width=.5,
                           text=counts, textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y} published<extra></extra>"))
    fig.update_xaxes(type="category", showline=True, linecolor=INK)
    fig.update_yaxes(visible=False, range=[0, max(counts) * 1.18])
    return fig


def area_map():
    """One dot per piece of work: area by year. Filled = published, ring = 2026 talk, pale = under way."""
    latest = max(p["year"] for p in PUBS)
    cols = [str(y) for y in range(min(p["year"] for p in PUBS), latest + 1)] + ["2026 talks", "Under way"]
    work = [(p["area"], str(p["year"]), "Published", p["title"], p["venue"]) for p in PUBS]
    work += [(p["area"], "2026 talks", p["status"], p["title"], p["event"]) for p in PROFILE["presentations"]]
    work += [(p["area"], "Under way", "Under review or in preparation", p["topic"], "") for p in PROFILE["in_progress"]]
    cells = {}
    for w in work:
        cells.setdefault(w[:2], []).append(w)
    style = {"pub": dict(color=TEAL, size=13, line=dict(color="white", width=2)),
             "talk": dict(color="white", size=10, line=dict(color=TEAL, width=3)),
             "wip": dict(color="#9CC3C6", size=13, line=dict(color="white", width=2))}
    pts = {k: ([], [], []) for k in style}
    for (area, col), ws in cells.items():
        kind = "talk" if col == "2026 talks" else "wip" if col == "Under way" else "pub"
        for i, w in enumerate(ws):
            xs, ys, ts = pts[kind]
            per_row = ws[i // 2 * 2:i // 2 * 2 + 2]  # two dots to a line, so they stay apart on a phone
            xs.append(cols.index(col) + (i % 2 - (len(per_row) - 1) / 2) * .3)
            ys.append(AREAS.index(area) + (i // 2 - (len(ws) - 1) // 2 / 2) * .3)
            ts.append(f"<b>{escape(wrap(w[3])).replace('&lt;br&gt;', '<br>')}</b><br>{escape(w[4])}{'<br>' if w[4] else ''}{w[2]}")
    fig = go.Figure([go.Scatter(x=x, y=y, mode="markers", marker=style[k], text=t,
                                hovertemplate="%{text}<extra></extra>") for k, (x, y, t) in pts.items()])
    fig.add_vline(x=len(cols) - 2.5, line=dict(color=RULE, width=1))
    fig.update_xaxes(tickvals=list(range(len(cols))), ticktext=[c.replace(" ", "<br>") for c in cols], ticks="", side="top",
                     range=[-.55, len(cols) - .45], showgrid=False, zeroline=False)
    for i, name in enumerate(AREAS):
        fig.add_annotation(x=0, xref="paper", y=i - .42, text=name, showarrow=False, xanchor="left", yanchor="middle",
                           font=dict(size=14, color=MUTED))
        fig.add_hline(y=i - .66, line=dict(color="#E1E9E9", width=1), layer="below")
    fig.update_yaxes(visible=False, range=[len(AREAS) - .6, -.7])
    return fig


def citations():
    top = sorted([p for p in PUBS if p["crossref_citations"] >= 5], key=lambda p: p["crossref_citations"])
    n = [p["crossref_citations"] for p in top]
    fig = go.Figure(go.Bar(y=list(range(len(top))), x=n, orientation="h", marker=dict(color=TEAL, cornerradius=4), width=.3,
                           text=n, textposition="outside", cliponaxis=False,
                           customdata=[[escape(wrap(p["title"])).replace("&lt;br&gt;", "<br>"), p["venue"]] for p in top],
                           hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>%{x} citations<extra></extra>"))
    for i, p in enumerate(top):  # labels sit above the bars, so long titles never squeeze the plot
        fig.add_annotation(x=0, y=i + .4, text=escape(f"{short(p['title'])} ({p['year']})"), showarrow=False,
                           xanchor="left", yanchor="middle", xshift=-3, font=dict(size=14, color=MUTED))
    fig.update_xaxes(visible=False, range=[0, max(n) * 1.1])
    fig.update_yaxes(visible=False, range=[-.4, len(top) - .3])
    return fig


def pub_table(pubs):
    return pd.DataFrame([{"Year": p["year"], "Title": p["title"], "Authors": ", ".join(p["authors"]), "Venue": p["venue"],
                          "Details": p["detail"], "Type": p["type"], "Area": p["area"], "Quartile": p["quartile"] or "",
                          "Crossref citations": p["crossref_citations"], "DOI": f"https://doi.org/{p['doi']}"} for p in pubs])


def bibtex(pubs):
    kind = {"Journal article": ("article", "journal"), "Conference paper": ("inproceedings", "booktitle"),
            "Book chapter": ("incollection", "booktitle")}
    out = []
    for p in pubs:
        entry, field = kind[p["type"]]
        # "Agughasi V. I." -> "Agughasi, V. I."; single names stay as they are
        names = " and ".join(re.sub(r"^(\S+) (.+)$", r"\1, \2", a) for a in p["authors"])
        vol = re.match(r"(\d+)(?:\((\d+)\))?, (.+)", p["detail"])
        extra = (f"  volume = {{{vol[1]}}},\n" + (f"  number = {{{vol[2]}}},\n" if vol[2] else "") + f"  pages = {{{vol[3].replace('-', '--')}}},\n"
                 if vol else f"  pages = {{{p['detail'].replace('-', '--')}}},\n")
        key = p["doi"].split("/")[1].replace(".", "_").replace("(", "").replace(")", "")
        out.append(f"@{entry}{{{key},\n  title = {{{{{p['title']}}}}},\n  author = {{{names}}},\n"
                   f"  {field} = {{{p['venue']}}},\n{extra}  year = {{{p['year']}}},\n  doi = {{{p['doi']}}}\n}}")
    return "\n\n".join(out)


def pub_rows(pubs):
    items = []
    for p in pubs:
        names = ", ".join(f'<span class="me">{a}</span>' if a == LEAD else escape(a) for a in p["authors"])
        bits = [f"<i>{escape(p['venue'])}</i>, {p['detail']}"]
        if p["quartile"]:
            bits.append(f'<span class="tag">{p["quartile"]}</span>')
        if p["crossref_citations"]:
            n = p["crossref_citations"]
            bits.append(f"{n} citation{'s' if n != 1 else ''}")
        items.append((f"{p['year']}<br>{p['type']}",
                      f'<a href="https://doi.org/{p["doi"]}" target="_blank" rel="noopener">{escape(p["title"])}</a>',
                      f"{names}<br>{' · '.join(bits)}"))
    rows(items)


# ---------------------------------------------------------------- pages
def home():
    st.title("Medical AI that clinicians can check")
    lead("TIMELI develops trustworthy AI for medical imaging and healthcare. The models are built to be accurate, "
         "to show their reasoning, and to be light enough to run at the point of care.")
    st.html(f"""<div class="nums">
    <div><b>{len(PUBS)}</b><span>published works</span></div>
    <div><b>{METRICS['scholar_citations']}</b><span>citations, Google Scholar</span></div>
    <div><b>{METRICS['h_index']}</b><span>h-index</span></div>
    <div><b>{METRICS['i10_index']}</b><span>i10-index</span></div></div>""")
    note(f"Google Scholar figures are for Dr. Agughasi Victor Ikechukwu, as of {METRICS['scholar_as_of']}.")

    st.header("Latest recognition")
    rows([(a["year"], escape(a["title"]), escape(a["text"])) for a in PROFILE["awards"][:2]])

    st.header("What the group works on")
    rows([(f"{sum(p['area'] in f['area'] for p in PUBS)} published" if f["area"] else "Across all areas",
           f["name"], f["text"]) for f in PROFILE["focus"]])

    st.header("Most cited work")
    pub_rows(sorted(PUBS, key=lambda p: -p["crossref_citations"])[:3])
    st.page_link(PAGES["pubs"], label="See all publications", icon=":material/arrow_forward:")


def research():
    st.title("Research and trends")
    lead("The group began with one question, how to read a chest X-ray reliably, and has carried the methods into other "
         "images, other diseases and smaller devices.")

    st.header("Where the work has gone")
    note("Each dot is one piece of work. Filled dots are published, rings are 2026 conference talks, and pale dots are "
         "under review or in preparation. Hover over a dot, or tap it, for the title.")
    chart(area_map(), 540, "map")

    st.header("How the questions changed")
    rows([(p["years"], p["title"], p["text"]) for p in PROFILE["phases"]])

    st.header("Published works per year")
    chart(output_by_year(), 280, "years")

    st.header("Citations by paper")
    total = sum(p["crossref_citations"] for p in PUBS)
    note(f"Papers with five or more citations in Crossref on {METRICS['crossref_as_of']} ({total} in total). Crossref counts "
         "only citations deposited by publishers, so its figures are lower than Google Scholar's.")
    chart(citations(), 560, "cites")
    with st.expander("Show the numbers as a table"):
        st.dataframe(pub_table(PUBS)[["Year", "Title", "Area", "Type", "Crossref citations"]], hide_index=True, width="stretch")

    st.header("Under way")
    note("Manuscripts under review or in preparation, listed by topic. Venues are added once a paper is accepted.")
    rows([(w["area"], escape(w["topic"]), "") for w in PROFILE["in_progress"]])


def publications():
    st.title("Publications")
    published, talks = st.tabs([f"Published ({len(PUBS)})", f"2026 conference talks ({len(PROFILE['presentations'])})"])
    with published:
        a, b, c = st.columns([2, 1, 1])
        q = a.text_input("Search title, author or venue", placeholder="For example, COPD").strip().lower()
        area = b.selectbox("Area", ["All areas"] + [x for x in AREAS if any(p["area"] == x for p in PUBS)])
        kind = c.selectbox("Type", ["All types"] + sorted({p["type"] for p in PUBS}))
        hits = [p for p in PUBS if (not q or q in f"{p['title']} {' '.join(p['authors'])} {p['venue']} {p['year']}".lower())
                and area in ("All areas", p["area"]) and kind in ("All types", p["type"])]
        if hits:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"{len(hits)} of {len(PUBS)} works")
                st.download_button("BibTeX", bibtex(hits), "timeli_publications.bib", "text/plain", icon=":material/download:")
                st.download_button("CSV", pub_table(hits).to_csv(index=False).encode("utf-8-sig"), "timeli_publications.csv",
                                   "text/csv", icon=":material/download:")
            pub_rows(hits)
            note(f"Citation counts are from Crossref, {METRICS['crossref_as_of']}. Journal quartiles are as recorded by the author.")
        else:
            st.info("No publication matches these filters. Clear the search box or choose All areas.")
    with talks:
        note("Conference papers from 2026. They move to the published list once the proceedings appear.")
        rows([(p["date"], escape(p["title"]), f'{escape(p["authors"])}<br>{escape(p["event"])} · <span class="tag">{p["status"]}</span>')
              for p in PROFILE["presentations"]])


def department():
    st.title("Contributions to CS&ME, DSU")
    lead(escape(PROFILE["dsu"]["intro"]))
    for section in PROFILE["dsu"]["sections"]:
        st.header(section["name"])
        rows([(escape(i["when"]), escape(i["title"]),
               escape(i["text"]) + (f'<br><span class="tag">{escape(i["status"])}</span>' if i["status"] else ""))
              for i in section["items"]])
    note("Conference papers from 2026 are listed under Publications, and all awards under Awards.")


def recognition():
    st.title("Awards and memberships")
    st.header("Awards")
    rows([(a["year"], escape(a["title"]), escape(a["text"])) for a in PROFILE["awards"]])
    st.header("Professional memberships")
    rows([(a["year"], escape(a["title"]), escape(a["text"])) for a in PROFILE["service"]])
    st.page_link(PAGES["dsu"], label="Teaching, panels and roles at DSU", icon=":material/arrow_forward:")


def people():
    st.title("People and contact")
    st.header("Group lead")
    links = " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in PROFILE["links"].items())
    rows([("Founder and lead", "Dr. Agughasi Victor Ikechukwu",
           "Senior Assistant Professor, Department of Computer Science and Medical Engineering, School of Engineering, "
           f"Dayananda Sagar University, Bengaluru.<br>{links}")])
    st.header("Positions")
    rows([(p["years"], p["what"], p["where"]) for p in PROFILE["posts"]])
    st.header("Education")
    rows([(e["years"], e["what"], e["where"] + (f"<br>{e['note']}" if e["note"] else "")) for e in PROFILE["education"]])
    st.header("Co-authors on published work")
    count = {}
    for p in PUBS:
        for a in p["authors"]:
            if a != LEAD:
                count[a] = count.get(a, 0) + 1
    note(", ".join(f"{escape(a)} ({n})" for a, n in sorted(count.items(), key=lambda x: (-x[1], x[0])))
         + ". The number is how many published works they share with the group lead.")
    st.header("Work with the group")
    lead("Clinicians with a question about imaging, students looking for a project, and researchers who want to test a model "
         "on new data are welcome to write.")
    st.link_button("Email the group lead", f"mailto:{PROFILE['email']}", type="primary", icon=":material/mail:")
    note(PROFILE["email"])


PAGES = {"home": st.Page(home, title="Home", default=True),
         "research": st.Page(research, title="Research", url_path="research"),
         "pubs": st.Page(publications, title="Publications", url_path="publications"),
         "awards": st.Page(recognition, title="Awards", url_path="awards"),
         "dsu": st.Page(department, title="At DSU", url_path="dsu"),
         "people": st.Page(people, title="People", url_path="people")}

st.logo(str(ASSETS / "timeli_logo_short.png"), size="large")
st.navigation(list(PAGES.values()), position="top").run()
st.html('<p class="note" style="border-top:1px solid #CBD7D8;padding-top:1rem;margin-top:3rem">TIMELI Research Group: Trustworthy '
        'Imaging, Medical Edge Learning and Intelligence. Research prototypes described here are not medical devices.</p>')
