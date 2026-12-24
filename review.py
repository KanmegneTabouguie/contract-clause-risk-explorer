import json
from datetime import UTC, datetime

import streamlit as st

from contract_clause_risk_explorer.app import build_explore, build_explorer
from contract_clause_risk_explorer.domain.models import Clause, HumanReview
from contract_clause_risk_explorer.infrastructure.audit import InMemoryAudit

st.set_page_config(page_title="Clause Risk Explorer", layout="centered")
st.title("Clause Risk Explorer")
mode = st.radio(
    "Analysis mode", ["Local rules", "Send to model provider"], horizontal=True
)
model = st.text_input("LiteLLM model") if mode.startswith("Send") else ""
text = st.text_area("Contract clause", height=180, max_chars=20000)
signature = (text, mode, model)
if st.session_state.get("signature") != signature:
    st.session_state.pop("report", None)

if st.button(
    "Explore clause",
    type="primary",
    disabled=not text.strip() or (mode.startswith("Send") and not model.strip()),
):
    st.session_state.pop("report", None)
    try:
        with st.spinner("Checking readings and citations…"):
            audit = st.session_state.setdefault("audit", InMemoryAudit())
            explore = build_explore(build_explorer(model or None), audit=audit)
            st.session_state.report = explore.run(Clause(text=text))
        st.session_state.signature = signature
        st.session_state.pop("review", None)
    except Exception as exc:  # noqa: BLE001 - provider errors may carry private clause text
        st.error(
            f"Analysis failed ({type(exc).__name__}). "
            "Check the model configuration and try again."
        )

if "report" in st.session_state:
    report = st.session_state.report
    st.caption(report.disclaimer)
    if report.abstained:
        st.info(report.abstain_reason)
    for risk in report.risks:
        st.subheader(f"{risk.title}  ·  {risk.category}")
        st.text(risk.reading)
        label = "unverified" if risk.kind == "absence" else f"score {risk.score}/9"
        st.caption(f"{label} · likelihood {risk.likelihood} · impact {risk.impact}")
        for span in risk.cited_spans:
            st.code(span.text, language=None, wrap_lines=True)
            st.caption(f"Characters {span.start}–{span.end} (exclusive)")
    with st.expander("Explored branches"):
        st.json([branch.model_dump() for branch in report.explored_tree])
    st.download_button(
        "Download report",
        report.model_dump_json(indent=2),
        "clause-review.json",
        "application/json",
    )

    with st.form(key=f"review-{report.report_id}"):
        reviewer = st.text_input("Reviewer")
        decision = st.selectbox("Decision", ["Accept flags", "Dismiss", "Escalate"])
        note = st.text_area("Review note")
        if st.form_submit_button("Record decision") and reviewer.strip():
            review = HumanReview(
                report_id=report.report_id,
                decision=decision.lower().replace(" ", "_"),
                reviewer=reviewer.strip(),
                note=note,
                decided_at=datetime.now(UTC),
            )
            st.session_state.audit.record_review(review)  # fail-closed: report was recorded
            st.session_state.review = review
    if "review" in st.session_state:
        review = st.session_state.review
        st.success(f"Recorded {review.decision} for this session.")
        st.download_button(
            "Download reviewed report",
            json.dumps(
                {"report": report.model_dump(mode="json"),
                 "human_review": review.model_dump(mode="json")},
                indent=2,
            ),
            "reviewed-clause.json",
            "application/json",
        )
