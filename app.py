import pandas as pd
import pydeck as pdk
import requests
import streamlit as st

from config import API_URL, AREAS

st.set_page_config(page_title="CivicPulse", page_icon="📍", layout="wide")
st.markdown("""
<style>
.banner {background:#12384a; color:#fff; padding:1.4rem 1.6rem; border-radius:4px;
         border-bottom:6px solid #f2b705; margin-bottom:1rem;}
.banner h1 {color:#fff; margin:0; padding:0; font-family:Georgia,serif;}
.banner p {margin:.3rem 0 0;}
[data-testid="stMetric"] {border-left:4px solid #12384a; padding-left:.8rem;}
</style>
<div class="banner"><h1>CivicPulse</h1>
<p>Public complaints in, recurring civic problems out.</p></div>
""", unsafe_allow_html=True)


def call_api(method, path, **kwargs):
    try:
        response = requests.request(method, API_URL + path, timeout=120, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"Request failed. Is the API running? (python -m uvicorn api:app)\n\n{error}")
        st.stop()


submit_tab, map_tab, issue_tab, repeat_tab = st.tabs(
    ["File a complaint", "Priority map", "Issue history", "Recurring problems"])

with submit_tab:
    area = st.selectbox("Area", list(AREAS))
    pin = st.checkbox("I know the exact spot")
    latitude = longitude = None
    if pin:
        st.caption("In Google Maps, right-click the spot to copy its latitude and longitude.")
        left, right = st.columns(2)
        latitude = left.number_input("Latitude", value=AREAS[area][0], format="%.5f", key=f"lat_{area}")
        longitude = right.number_input("Longitude", value=AREAS[area][1], format="%.5f", key=f"lon_{area}")
    text = st.text_area("What is the problem?",
                        placeholder="There has been no water supply in our area for three days.")
    if st.button("Submit complaint", type="primary"):
        if len(text.strip()) < 10:
            st.warning("Please describe the problem in at least 10 characters.")
        else:
            result = call_api("POST", "/complaints", json={
                "text": text[:1000], "area": area, "latitude": latitude, "longitude": longitude})
            st.success(f"Complaint #{result['id']} saved")
            a, b = st.columns(2)
            a.metric("Category", result["category"])
            b.metric("Urgency", result["urgency"])
            if result["duplicate_of"]:
                st.info(f"Added to existing issue #{result['duplicate_of']}.")

issues = pd.DataFrame(call_api("GET", "/issues"))
COLUMNS = ["issue_id", "priority", "status", "category", "area", "reports",
           "days_open", "urgency", "first_reported", "problem"]

with map_tab:
    if issues.empty:
        st.info("No complaints yet. File one, or run: python sample_data.py")
    else:
        active = issues[issues["status"] != "Resolved"]
        a, b, c = st.columns(3)
        a.metric("Open", int((issues["status"] == "Open").sum()))
        b.metric("In progress", int((issues["status"] == "In progress").sum()))
        c.metric("Resolved", int((issues["status"] == "Resolved").sum()))
        if not active.empty:
            spots = active.copy()
            spots["lat"] = [r.latitude if pd.notna(r.latitude) else AREAS[r.area][0] for r in spots.itertuples()]
            spots["lon"] = [r.longitude if pd.notna(r.longitude) else AREAS[r.area][1] for r in spots.itertuples()]
            spots = spots.groupby(["area", "lat", "lon"], as_index=False).agg(
                count=("issue_id", "size"), priority=("priority", "max"))
            layer = pdk.Layer("ScatterplotLayer", data=spots, get_position=["lon", "lat"],
                              get_radius="200 + priority * 5", get_fill_color=[214, 69, 65, 170],
                              pickable=True)
            view = pdk.ViewState(latitude=20.295, longitude=85.825, zoom=11)
            st.pydeck_chart(pdk.Deck(
                layers=[layer], initial_view_state=view, map_style="light",
                tooltip={"text": "{area}: {count} issue(s), top priority {priority}"}))
        st.subheader("Fix these first")
        st.dataframe(active[COLUMNS], hide_index=True)
        st.caption("Priority out of 100 = urgency (40) + number of reports (40) + days open (20).")

with issue_tab:
    if issues.empty:
        st.info("No issues yet.")
    else:
        labels = {r.issue_id: f"#{r.issue_id} {r.category} in {r.area} ({r.reports} reports)"
                  for r in issues.itertuples()}
        issue_id = st.selectbox("Choose an issue", sorted(labels), format_func=labels.get)
        current = issues[issues["issue_id"] == issue_id].iloc[0]
        statuses = ["Open", "In progress", "Resolved"]
        new_status = st.selectbox("Status", statuses, index=statuses.index(current["status"]),
                                  key=f"status_{issue_id}_{current['status']}")
        if st.button("Update status"):
            call_api("PATCH", f"/issues/{issue_id}", json={"status": new_status})
            st.rerun()
        record = call_api("GET", f"/issues/{issue_id}")
        st.markdown("**Every report of this problem**")
        st.dataframe(pd.DataFrame(record["reports"]), hide_index=True)
        st.markdown("**Status history**")
        st.dataframe(pd.DataFrame(record["status_changes"]), hide_index=True)

with repeat_tab:
    complaints = pd.DataFrame(call_api("GET", "/complaints"))
    a, b = st.columns(2)
    days = a.slider("Within the last (days)", 7, 90, 30)
    minimum = b.slider("Reports needed", 2, 10, 3)
    if not complaints.empty:
        complaints = complaints[pd.to_datetime(complaints["created_at"])
                                >= pd.Timestamp.now() - pd.Timedelta(days=days)]
    report = pd.DataFrame()
    if not complaints.empty:
        report = complaints.groupby(["area", "category"], as_index=False).agg(
            reports=("id", "size"), latest=("created_at", "max"))
        report = report[report["reports"] >= minimum].sort_values("reports", ascending=False)
    if report.empty:
        st.info("No recurring problem with these settings.")
    else:
        st.dataframe(report, hide_index=True)
        st.bar_chart(report.assign(problem=report["area"] + " - " + report["category"]),
                     x="problem", y="reports")
        st.download_button("Download report (CSV)", report.to_csv(index=False),
                           "recurring_problems.csv", "text/csv")
