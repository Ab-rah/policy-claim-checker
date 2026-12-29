"""Run with python -m streamlit run app.py."""
import json
import streamlit as st

from checker import check
from examples import POLICY
from semantic import check_semantic

st.set_page_config(page_title="Policy review", page_icon="🔎", layout="wide")
st.caption("SUPPORT QUALITY   /   CLAIM CHECKER")
st.title("Policy review")
st.write("Check each promise in a customer reply against the policy. Edit the example to try your own.")
mode = st.radio("Review mode", ["Rules", "Hybrid", "Compare"], horizontal=True)
if mode != "Rules":
    st.caption("Hybrid runs locally. First use downloads two models. Model scores are estimates, not guarantees.")

with st.form("review"):
    left, right = st.columns(2)
    policy = left.text_area("Reference policy", POLICY, height=160)
    answer = right.text_area("Customer reply", "Helmets cost nothing. Locks are included. Delivery costs $12.", height=160)
    submitted = st.form_submit_button("Check claims", type="primary")

if not submitted:
    st.stop()
if not policy.strip() or not answer.strip():
    st.warning("Enter both the policy and the reply.")
    st.stop()

reports = {}
if mode != "Hybrid":
    reports["Rules"] = check(policy, answer)
if mode != "Rules":
    try:
        with st.spinner("Retrieving policy passages and checking claims…"):
            reports["Hybrid"] = check_semantic(policy, answer)
    except (ImportError, OSError, RuntimeError, ValueError) as exc:
        st.error("Hybrid unavailable. Check requirements.txt and the model download. Rules can run offline.")
        st.text(str(exc))
        if not reports:
            st.stop()

rows = next(iter(reports.values()))
if not rows:
    st.warning("No statements found.")
    st.stop()
st.subheader(f"Review results · {len(rows)} claims")
if len(reports) == 2:
    changed = sum(a["verdict"] != b["verdict"] for a, b in zip(*reports.values()))
    st.caption(f"Verdicts changed on {changed} of {len(rows)} claims. Check the evidence before accepting changes.")

colors = {"supported": "green", "unsupported": "orange", "contradicted": "red"}
for index, row in enumerate(rows):
    with st.container(border=True):
        st.caption(f"CLAIM {index + 1:02}")
        st.text(row["claim"])
        for col, (name, records) in zip(st.columns(len(reports)), reports.items()):
            item = records[index]
            label = item["verdict"]
            with col:
                st.markdown(f"**{name}** · :{colors[label]}[**{label.title()}**]")
                st.write(item["reason"])
                st.caption("POLICY EXCERPT")
                st.text(item["policy_text"] or "No matching passage")
st.download_button("Download JSON", json.dumps(reports, indent=2), "review.json", "application/json")
