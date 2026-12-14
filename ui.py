from html import escape

import streamlit as st


def banner(name, topic, title, caption, ink, accent):
    st.set_page_config(page_title=name, layout="wide")
    st.markdown(f"""
    <style>
    .block-container {{max-width:1340px; padding:2.4rem 3rem 3rem}}
    header[data-testid="stHeader"] {{background:transparent;height:0px}}
    .headline {{padding:24px 32px 26px;background:{ink};color:white;border-radius:16px;
      border-left:9px solid {accent};margin-bottom:5px}}
    .headline .sup {{font-size:12px;letter-spacing:1.75px;font-weight:700;color:white}}
    .headline .sup span {{color:{accent}}}
    .headline h1 {{font-size:clamp(22px,3vw,34px);line-height:1.2;color:white;
      margin:13px 0 7px;padding:0;letter-spacing:-.7px}}
    .headline small {{font-size:15px;line-height:1.4;color:#ebeff5}}
    .tile {{border:1px solid #dfe6ee;border-radius:14px;padding:16px 19px;background:white;
      color:#435067;min-height:121px}}
    .tile b {{display:block;color:{ink};font-size:clamp(21px,2.1vw,30px);letter-spacing:-.5px}}
    .tile span {{font-size:14px;font-weight:600;line-height:21px}}
    .tile small {{font-size:13px;color:#516077}}
    div[role="radiogroup"] label {{border:1px solid #dce5ed;padding:.4rem 1rem;border-radius:20px}}
    div[data-testid="stTabs"] button p {{font-size:16px;font-weight:600}}
    @media(max-width:700px) {{ .block-container {{padding:2rem 1rem}} .headline {{padding:17px}} }}
    </style>
    <div class="headline"><div class="sup"><span>{escape(name.upper())}</span>
    &nbsp; / &nbsp; {escape(topic.upper())} &nbsp; · &nbsp; SIMULATION</div>
    <h1>{escape(title)}</h1><small>{escape(caption)}</small></div>
    """, unsafe_allow_html=True)


def kpis(*items):
    for col, (label, value, note) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="tile"><span>{escape(label)}</span>'
                     f'<b>{escape(str(value))}</b><small>{escape(note)}</small></div>',
                     unsafe_allow_html=True)


def fr(value, digits=0):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def download(df, label, file):
    st.download_button(label, df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name=file, mime="text/csv", key=file)


def table(df, max_rows=10):
    st.dataframe(df, hide_index=True, width="stretch", height=min(len(df)+1, max_rows+1)*35+4)
