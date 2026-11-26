"""Campus Catalyst web app. Built entirely with Python and Streamlit (no hand-written HTML)."""
from pathlib import Path
import sys
import tempfile
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from campus_catalyst.storage import Store
from campus_catalyst.logic import Manager, RegistrationError
from campus_catalyst.models import CATEGORIES, DEPARTMENTS, STATUS_CONFIRMED, STATUS_WAITLISTED, STATUS_CANCELLED
from campus_catalyst.reports import compute_summary, compute_warnings, render_markdown
from campus_catalyst.importer import import_csv

st.set_page_config(page_title="Campus Catalyst", page_icon="🎓", layout="wide")
st.title("🎓 Campus Catalyst")
st.caption("College Event Registration Manager")
st.markdown("Manage college events, participant registrations, capacity, waitlists and reports.")

# Streamlit reruns the script on every interaction; cache the manager for this session.
@st.cache_resource
def get_manager():
    data_path = Path(tempfile.gettempdir()) / "campus_catalyst_store.json"
    return Manager(Store(str(data_path)))

mgr = get_manager()
if mgr.store.load_notice and "notice_shown" not in st.session_state:
    st.info(mgr.store.load_notice)
    st.session_state.notice_shown = True

def events_frame():
    rows=[]
    summary = {p['event'].event_id:p for p in compute_summary(mgr)['per_event']}
    for e in mgr.store.events:
        p=summary[e.event_id]
        rows.append({"ID":e.event_id,"Event":e.name,"Category":e.category,"Date":e.date,"Deadline":e.deadline,"Venue":e.venue,"Confirmed":f"{p['confirmed']}/{e.capacity}","Waitlist":p['waitlisted'],"Fill %":p['fill_pct'],"Status":p['status']})
    return pd.DataFrame(rows)

def registrations_frame(regs=None):
    regs = mgr.store.registrations if regs is None else regs
    evs={e.event_id:e.name for e in mgr.store.events}
    return pd.DataFrame([{"Reg ID":r.reg_id,"Event":evs.get(r.event_id,r.event_id),"Name":r.name,"Roll No":r.roll_no,"Department":r.department,"Year":r.year,"Email":r.email,"Phone":r.phone,"Status":r.status,"Registered":r.registered_at} for r in regs])

with st.sidebar:
    st.header("Navigation")
    page=st.radio("Open section",["Dashboard","Events","Register participant","Cancel registration","Search registrations","Import CSV","Reports & export"])
    st.divider()
    st.caption("Campus Catalyst · Python + Streamlit")

if page == "Dashboard":
    s=compute_summary(mgr)
    a,b,c,d=st.columns(4)
    a.metric("Events",s['total_events']); b.metric("Registrations",s['total_registrations']); c.metric("Confirmed",s['confirmed']); d.metric("Waitlisted",s['waitlisted'])
    a,b,c=st.columns(3)
    a.metric("Cancelled",s['cancelled']); b.metric("Average fill rate",f"{s['avg_fill_pct']}%"); c.metric("Top department",s['top_department'])
    st.subheader("Event overview")
    df=events_frame()
    if df.empty: st.info("No events yet. Add an event from the Events section.")
    else:
        st.dataframe(df,use_container_width=True,hide_index=True)
        chart_df=pd.DataFrame([{"Event":p['event'].name,"Confirmed":p['confirmed'],"Waitlisted":p['waitlisted']} for p in s['per_event']]).set_index("Event")
        st.subheader("Registrations by event")
        st.bar_chart(chart_df)
    warns=compute_warnings(mgr)
    st.subheader("Alerts")
    if warns:
        for level,msg in warns:
            (st.error if level=="CRITICAL" else st.warning if level=="WARNING" else st.info)(f"{level}: {msg}")
    else: st.success("No alerts right now.")

elif page == "Events":
    st.subheader("All events")
    df=events_frame()
    if df.empty: st.info("No events have been created yet.")
    else: st.dataframe(df,use_container_width=True,hide_index=True)
    st.divider(); st.subheader("Add a new event")
    with st.form("add_event"):
        name=st.text_input("Event name")
        category=st.selectbox("Category",CATEGORIES)
        event_date=st.date_input("Event date")
        deadline=st.date_input("Registration deadline")
        venue=st.text_input("Venue")
        capacity=st.number_input("Capacity",min_value=1,max_value=5000,value=50)
        submitted=st.form_submit_button("Create event",type="primary")
    if submitted:
        try:
            if not name.strip() or not venue.strip(): raise ValueError("Event name and venue are required.")
            ev=mgr.add_event(name.strip(),category,event_date.isoformat(),deadline.isoformat(),venue.strip(),int(capacity))
            st.success(f"Created {ev.name} ({ev.event_id}).")
            st.rerun()
        except (ValueError,RegistrationError) as e: st.error(str(e))

elif page == "Register participant":
    st.subheader("Register a participant")
    if not mgr.store.events: st.warning("Create an event first.")
    else:
        options={f"{e.event_id} — {e.name}":e.event_id for e in mgr.store.events}
        with st.form("register"):
            selected=st.selectbox("Choose event",list(options))
            name=st.text_input("Full name")
            email=st.text_input("Email")
            phone=st.text_input("10-digit mobile number")
            roll=st.text_input("Roll number")
            dept=st.selectbox("Department",DEPARTMENTS)
            year=st.selectbox("Year",[1,2,3,4])
            submitted=st.form_submit_button("Register",type="primary")
        if submitted:
            try:
                from campus_catalyst import validation as v
                reg=mgr.register(options[selected],v.v_name(name),v.v_email(email),v.v_phone(phone),v.v_roll(roll),v.v_department(dept),v.v_year(year))
                if reg.status==STATUS_CONFIRMED: st.success(f"Registration successful! Your ID is {reg.reg_id}. Status: CONFIRMED.")
                else: st.warning(f"Event is full. Your ID is {reg.reg_id}. You have been added to the WAITLIST.")
                st.rerun()
            except (ValueError,RegistrationError) as e: st.error(str(e))

elif page == "Cancel registration":
    st.subheader("Cancel a registration")
    active=[r for r in mgr.store.registrations if r.status != STATUS_CANCELLED]
    if not active: st.info("There are no active registrations.")
    else:
        choices={f"{r.reg_id} — {r.name} ({r.event_id}, {r.status})":r.reg_id for r in active}
        chosen=st.selectbox("Select registration",list(choices))
        if st.button("Cancel registration",type="primary"):
            try:
                promoted=mgr.cancel(choices[chosen])
                st.success("Registration cancelled.")
                if promoted: st.info(f"{promoted.name} ({promoted.reg_id}) was automatically promoted from the waitlist.")
                st.rerun()
            except RegistrationError as e: st.error(str(e))

elif page == "Search registrations":
    st.subheader("Search and filter participants")
    x,y,z=st.columns(3)
    keyword=x.text_input("Keyword (name, email, roll or ID)")
    category=y.selectbox("Category",[""]+CATEGORIES)
    department=z.selectbox("Department",[""]+DEPARTMENTS)
    x,y=st.columns(2)
    status=x.selectbox("Status",["",STATUS_CONFIRMED,STATUS_WAITLISTED,STATUS_CANCELLED])
    event_id=y.selectbox("Event",[""]+[e.event_id for e in mgr.store.events])
    results=mgr.search(keyword,category,department,status,event_id)
    st.caption(f"{len(results)} result(s)")
    st.dataframe(registrations_frame(results),use_container_width=True,hide_index=True)

elif page == "Import CSV":
    st.subheader("Bulk import registrations")
    st.write("Upload a CSV with these columns: event_id, name, email, phone, roll_no, department, year.")
    uploaded=st.file_uploader("Choose CSV file",type=["csv"])
    if uploaded and st.button("Import registrations",type="primary"):
        with tempfile.NamedTemporaryFile(delete=False,suffix=".csv") as f:
            f.write(uploaded.getvalue()); temp_path=f.name
        count,errors,log_path=import_csv(mgr,temp_path)
        st.success(f"Imported {count} participant(s).")
        if errors:
            st.warning(f"{len(errors)} row(s) could not be imported.")
            st.dataframe(pd.DataFrame(errors,columns=["Row","Reason"]),use_container_width=True,hide_index=True)
        st.rerun()

elif page == "Reports & export":
    st.subheader("Executive summary")
    s=compute_summary(mgr); warns=compute_warnings(mgr)
    st.markdown(render_markdown(s,warns))
    st.download_button("Download executive summary (Markdown)",render_markdown(s,warns),file_name="campus_catalyst_summary.md",mime="text/markdown")
    df=registrations_frame()
    st.download_button("Download all registrations (CSV)",df.to_csv(index=False).encode("utf-8"),file_name="campus_catalyst_registrations.csv",mime="text/csv")
    st.subheader("Event attendee list")
    if mgr.store.events:
        event_map={f"{e.event_id} — {e.name}":e.event_id for e in mgr.store.events}
        selected=st.selectbox("Select event to export",list(event_map))
        include_wait=st.checkbox("Include waitlisted participants")
        ev_id=event_map[selected]
        attendees=[r for r in mgr.store.registrations if r.event_id==ev_id and (r.status==STATUS_CONFIRMED or (include_wait and r.status==STATUS_WAITLISTED))]
        att_df=registrations_frame(attendees)
        st.download_button("Download attendee list (CSV)",att_df.to_csv(index=False).encode("utf-8"),file_name=f"attendees_{ev_id}.csv",mime="text/csv")
    else: st.info("Create an event to export attendee lists.")

st.divider()
st.caption("Campus Catalyst · Built with Python. No hand-written HTML or JavaScript.")
