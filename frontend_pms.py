
import streamlit as st
import pandas as pd
import plotly.express as px
import random   # <- kept for activity labels
from datetime import date, timedelta
from backend_pms import PerformanceDB

st.set_page_config(page_title="⭐ Performance Management System", layout="wide")

# instantiate DB (backend will fallback to demo mode if connection fails)
DB = PerformanceDB()

# show banner if demo
if DB.demo:
    st.warning("⚠️ Running in DEMO mode (Postgres not connected or credentials failed). Use demo accounts like shuchi@example.com / 1623 or emp4@example.com / 1234.")

# session state
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user = None

# ------------------------- UI Helpers -------------------------
def login_form():
    st.markdown("<div style='text-align:center'>", unsafe_allow_html=True)
    st.markdown("<h1 style='font-size:34px;'>⭐ Performance Management System</h1>", unsafe_allow_html=True)
    st.markdown("</div>")
    st.write("")
    with st.form("login"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        if submit:
            user = DB.login_employee(email.strip(), password.strip())
            if user:
                st.session_state.logged_in = True
                st.session_state.user = user
                st.success(f"Welcome {user['first_name']} {user['last_name']} ({user['role_name']})")
            else:
                st.error("Invalid credentials. Try demo accounts: shuchi@example.com / 1623 or emp4@example.com / 1234")

def sidebar_menu(user):
    st.sidebar.markdown(f"**{user['first_name']} {user['last_name']}**")
    st.sidebar.write(user.get("job_title", ""))
    menu = ["Dashboard", "Goals", "Feedback", "Recognition", "Leaderboard", "Reports"]
    if user.get("role_name","").lower() == "hr" or (user.get("role_id") == None and DB.demo and user.get("role_name","").lower()=="hr"):
        menu.append("Workforce Analytics")
    menu.append("Logout")
    choice = st.sidebar.radio("Navigation", menu)
    return choice

# ------------------------- Dashboard -------------------------
def show_dashboard(user):
    st.header(f"Welcome, {user['first_name']} {user['last_name']} 🌟")
    # top metrics
    col1, col2, col3, col4 = st.columns(4)
    try:
        my_goals = DB.get_employee_goals(user["employee_id"])
        recs = DB.get_recognitions(5) if hasattr(DB, "get_recognitions") else []   # fixed
        feedbacks = DB.get_feedback_received(user["employee_id"]) if hasattr(DB, "get_feedback_received") else []
    except Exception:
        my_goals = []
        recs = []
        feedbacks = []

    col1.metric("My Goals", len(my_goals))
    col2.metric("Feedback Received", len(feedbacks))
    col3.metric("Recent Recognitions", len(recs))
    try:
        emp_list = DB.get_all_employees()
        col4.metric("Total Employees", len(emp_list))
    except Exception:
        col4.metric("Total Employees", "N/A")

    st.markdown("---")
    left, right = st.columns([2,1])
    with left:
        st.subheader("🗓️ Calendar (month view)")
        # simple calendar placeholder
        today = date.today()
        st.write(f"Today: {today}")
        st.write("Upcoming events:")
        st.write("- Submit your self-review (example reminder) —", today + timedelta(days=7))
        st.write("- Team offsite —", today + timedelta(days=14))

        st.subheader("Upcoming Goals (next 30 days)")
        if my_goals:
            dfg = pd.DataFrame(my_goals, columns=["Goal ID","Goal","Due Date","Status","Approved By","Approved Date"])
            # ensure Due Date is formatted
            if "Due Date" in dfg.columns:
                pass
            st.dataframe(dfg, use_container_width=True)
        else:
            st.info("No goals found. Add a goal in Goals tab.")

    with right:
        st.subheader("🔔 Notifications & Reminders")
        notifs = DB.get_notifications_for_employee(user["employee_id"]) if hasattr(DB, "get_notifications_for_employee") else []
        if notifs:
            # demo notifs may be list of dicts
            if isinstance(notifs, list):
                for n in notifs[:5]:
                    st.info(n.get("message", str(n)))
            else:
                dfn = pd.DataFrame(notifs)
                if "message" in dfn.columns:
                    for m in dfn["message"].head(5):
                        st.info(m)
        else:
            st.info("No new notifications. Example: Submit self-review by Sept 15.")

    # HR-only quick view on dashboard
    if user.get("role_name","").lower() == "hr" or (DB.demo and user.get("role_name","").lower()=="hr"):
        st.markdown("---")
        st.subheader("👥 Employee Directory (HR)")
        emps = DB.get_all_employees()
        if emps:
            df_emp = pd.DataFrame(emps, columns=["ID","First Name","Last Name","Email","Job Title","Department","Manager ID","Role"])
            # show reporting manager name if available
            if "Manager ID" in df_emp.columns:
                def mgr_name(mid):
                    try:
                        row = df_emp[df_emp["ID"]==mid]
                        if not row.empty:
                            return f"{row.iloc[0]['First Name']} {row.iloc[0]['Last Name']}"
                    except Exception:
                        pass
                    return None
                df_emp["Reporting Manager"] = df_emp["Manager ID"].apply(mgr_name)
            st.dataframe(df_emp.drop(columns=["Manager ID"]), use_container_width=True)

            # analytics
            st.subheader("Workforce Analytics")
            role_dist = DB.get_role_distribution()
            dept_dist = DB.get_department_distribution()
            gender_dist = DB.get_gender_distribution()
            if role_dist:
                df_roles = pd.DataFrame(role_dist, columns=["Role","Count"])
                fig = px.pie(df_roles, names="Role", values="Count", title="Role distribution")
                st.plotly_chart(fig, use_container_width=True)
            if dept_dist:
                df_dept = pd.DataFrame(dept_dist, columns=["Department","Count"])
                fig2 = px.bar(df_dept, x="Department", y="Count", title="Employees by Department")
                st.plotly_chart(fig2, use_container_width=True)
            if gender_dist:
                df_gender = pd.DataFrame(gender_dist, columns=["Gender","Count"])
                fig3 = px.bar(df_gender, x="Gender", y="Count", title="Gender distribution")
                st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No employee data available.")

# ------------------------- Goals page (ENHANCED with Tasks & Progress) -------------------------
def show_goals_page(user):
    st.header("🎯 Goals & Tasks")
    role = user.get("role_name","").lower()

    if role == "hr" or (DB.demo and user.get("role_name","").lower()=="hr"):
        st.subheader("All Employee Goals (HR view)")
        all_goals = DB.get_all_goals()
        if all_goals:
            df_all = pd.DataFrame(all_goals, columns=["Employee","Goal","Due Date","Status"])
            st.dataframe(df_all, use_container_width=True)
            st.markdown("**Goal Status Summary**")
            try:
                st.write(df_all["Status"].value_counts())
            except Exception:
                pass
        else:
            st.info("No goals found.")
        st.markdown("---")
        st.subheader("Set a goal (as HR for yourself)")
        with st.form("hr_goal"):
            gtxt = st.text_area("Goal description")
            due = st.date_input("Due date", min_value=date.today())
            ok = st.form_submit_button("Add Goal")
            if ok:
                success = DB.add_goal(user["employee_id"], gtxt, due)
                if success:
                    st.success("Goal added (HR) ✔")
                else:
                    st.error("Failed to add goal.")
    else:
        st.subheader("My Goals")
        my_goals = DB.get_employee_goals(user["employee_id"])
        if my_goals:
            dfg = pd.DataFrame(my_goals, columns=["Goal ID","Goal","Due Date","Status","Approved By","Approved Date"])

            # compute progress % per goal (based on tasks)
            progress_data = {}
            for gid in dfg["Goal ID"]:
                try:
                    tasks = DB.get_tasks_for_goal(gid)
                except Exception:
                    tasks = []
                if tasks:
                    # tasks rows are (task_id, description, due_date, status, approved_by)
                    done = sum(1 for t in tasks if (t[3] if len(t) > 3 else None) == "Completed" or (t[3] if len(t)>3 else None) == "Completed")
                    total = len(tasks)
                    pct = int((done / total) * 100) if total > 0 else 0
                else:
                    pct = 0
                progress_data[gid] = pct
            dfg["Progress %"] = dfg["Goal ID"].map(progress_data)
            st.dataframe(dfg, use_container_width=True)
        else:
            st.info("You have no goals yet.")

        st.markdown("### Add a goal")
        with st.form("add_goal"):
            gtxt = st.text_area("Describe your goal")
            due = st.date_input("Due date", min_value=date.today())
            submit = st.form_submit_button("Create Goal")
            if submit:
                ok = DB.add_goal(user["employee_id"], gtxt, due)
                if ok:
                    st.success("Goal added successfully")
                else:
                    st.error("Failed to add goal")

        st.markdown("---")
        st.subheader("📌 Tasks for my goals")
        # select goal to view tasks and add a new task
        try:
            my_goals = DB.get_employee_goals(user["employee_id"])
        except Exception:
            my_goals = []
        if my_goals:
            dfg = pd.DataFrame(my_goals, columns=["Goal ID","Goal","Due Date","Status","Approved By","Approved Date"])
            goal_choices = dfg["Goal ID"].tolist()
            sel_goal = st.selectbox("Select a goal to view/add tasks", goal_choices)
            # show tasks for selected goal
            try:
                tasks = DB.get_tasks_for_goal(sel_goal)
            except Exception:
                tasks = []
            if tasks:
                # tasks are (task_id, description, due_date, status, approved_by_name)
                df_tasks = pd.DataFrame(tasks, columns=["Task ID","Description","Due Date","Status","Approved By"])
                st.dataframe(df_tasks, use_container_width=True)
            else:
                st.info("No tasks found for this goal.")

            st.markdown("Add a new task (employees)")
            with st.form("add_task"):
                tdesc = st.text_area("Task description", key="tdesc")
                tdue = st.date_input("Task due date", min_value=date.today(), key="tdue")
                submit_task = st.form_submit_button("Add Task")
                if submit_task:
                    if not tdesc.strip():
                        st.error("Task description cannot be empty")
                    else:
                        ok = DB.add_task(user["employee_id"], sel_goal, tdesc.strip(), tdue)
                        if ok:
                            st.success("Task added (awaiting manager approval)")
                        else:
                            st.error("Failed to add task. Try again.")
            # allow employee to update status of their own tasks (only for approved tasks)
            st.markdown("Update your task status (for approved tasks)")
            if tasks:
                # build mapping of task_id to current status
                for t in tasks:
                    tid = t[0]
                    desc = t[1]
                    status = t[3] if len(t) > 3 else "Draft"
                    approved_by = t[4] if len(t) > 4 else None
                    cols = st.columns([4,1,2])
                    cols[0].write(f"{tid} — {desc}")
                    cols[1].write(f"Status: {status}")
                    if approved_by:
                        cols[2].write(f"Approved by: {approved_by}")
                    else:
                        # show button to notify that manager approval is pending
                        if status == "Draft":
                            cols[2].info("Awaiting manager approval")
                    # if task is approved (approved_by not None) and belongs to this employee, allow status changes
                    if approved_by and status in ["In Progress","Draft","Cancelled"]:
                        new_status = cols[2].selectbox(f"Update status for {tid}", ["In Progress","Completed","Cancelled"], index=0, key=f"status_{tid}")
                        if cols[2].button("Save", key=f"save_{tid}"):
                            ok = DB.update_task_status(tid, new_status)
                            if ok:
                                st.success("Task status updated")
                                st.experimental_rerun()
                            else:
                                st.error("Failed to update task status")
        else:
            st.info("You have no goals to add tasks to.")

        # Manager approval UI (if user is manager or HR)
        if user.get("role_name","").lower() in ["manager","hr"] or (DB.demo and user.get("role_name","").lower() in ["manager","hr"]):
            st.markdown("---")
            st.subheader("Manager: Approve Tasks")
            # show tasks which are Draft (pending approval)
            pending = []
            # if real DB: we don't have a global method to fetch pending tasks, so we'll scan goals and tasks
            try:
                # get all goals for manager's team: simplistic approach — show all Draft tasks in system
                # (this keeps change minimal; you can refine to manager->employee mapping later)
                if DB.demo:
                    pending = [t for t in DB.tasks if t["status"] == "Draft"]
                else:
                    DB.cur.execute("SELECT task_id, goal_id, description, due_date, status FROM employee_tasks WHERE status = 'Draft' ORDER BY created_at;")
                    pending = DB.cur.fetchall()
            except Exception:
                pending = []
            if pending:
                # normalize pending rows to a consistent display
                if DB.demo:
                    for t in pending:
                        cols = st.columns([3,1,1,1])
                        cols[0].write(f"{t['task_id']} — {t['description']}")
                        cols[1].write(f"Due: {t['due_date']}")
                        if cols[2].button("Approve", key=f"approve_demo_{t['task_id']}"):
                            ok = DB.approve_task(t["task_id"], user["employee_id"])
                            if ok:
                                st.success("Task approved")
                                st.experimental_rerun()
                            else:
                                st.error("Failed to approve")
                else:
                    # pending rows are tuples from DB
                    for t in pending:
                        cols = st.columns([3,1,1,1])
                        cols[0].write(f"{t[0]} — {t[2]}")
                        cols[1].write(f"Due: {t[3]}")
                        if cols[2].button("Approve", key=f"approve_db_{t[0]}"):
                            ok = DB.approve_task(t[0], user["employee_id"])
                            if ok:
                                st.success("Task approved")
                                st.experimental_rerun()
                            else:
                                st.error("Failed to approve")
            else:
                st.info("No pending tasks for approval.")

# ------------------------- Feedback page -------------------------
def show_feedback_page(user):
    st.header("💬 Feedback & Peer Review")
    st.subheader("Give feedback to a colleague")
    emps = DB.get_all_employees()
    df_emp = pd.DataFrame(emps, columns=["ID","First","Last","Email","Job Title","Department","Manager ID","Role"])
    choices = df_emp[df_emp["ID"] != user["employee_id"]].apply(lambda r: f"{r['ID']} — {r['First']} {r['Last']}", axis=1).tolist()
    if choices:
        to_sel = st.selectbox("Select colleague", choices)
        to_id = int(to_sel.split(" — ")[0])
    else:
        to_id = None
    with st.form("give_fb"):
        fb = st.text_area("Your feedback (constructive)")
        send = st.form_submit_button("Send feedback")
        if send:
            if not to_id:
                st.error("No recipient selected")
            elif not fb.strip():
                st.error("Write some feedback")
            else:
                ok = DB.add_feedback(user["employee_id"], to_id, fb.strip())
                if ok:
                    st.success("Feedback submitted")
                else:
                    st.error("Failed to submit feedback")
    st.markdown("---")
    st.subheader("Feedback received")
    recvd = DB.get_feedback_received(user["employee_id"])
    if recvd:
        df_fb = pd.DataFrame(recvd, columns=["Date","From","Comments"])
        st.dataframe(df_fb, use_container_width=True)
    else:
        st.info("No feedback received yet.")

# ------------------------- Recognition -------------------------
def show_recognition_page(user):
    st.header("🏆 Latest Recognition")
    recs = DB.get_recognitions(50) if hasattr(DB, "get_recognitions") else []
    if recs:
        df = pd.DataFrame(recs, columns=["Employee","Type","Description","Date"])
        # show only recognized employees and reason
        st.dataframe(df[["Employee","Type","Description"]].head(20), use_container_width=True)
    else:
        st.info("No recognitions yet.")

    # HR can add recognition
    if user.get("role_name","").lower() == "hr" or (DB.demo and user.get("role_name","").lower()=="hr"):
        st.markdown("---")
        st.subheader("Give recognition")
        emps = DB.get_all_employees()
        df_emp = pd.DataFrame(emps, columns=["ID","First","Last","Email","Job Title","Department","Manager ID","Role"])
        pick = st.selectbox("Employee", df_emp.apply(lambda r: f"{r['ID']} — {r['First']} {r['Last']}", axis=1).tolist())
        eid = int(pick.split(" — ")[0]) if pick else None
        with st.form("give_rec"):
            rtype = st.selectbox("Type", ["Spot Award","Top Performer","Team Player","Other"])
            desc = st.text_area("Reason")
            ok = st.form_submit_button("Give recognition")
            if ok:
                success = DB.add_reward(eid, rtype, desc or "Recognition")
                if success:
                    st.success("Recognition added")
                else:
                    st.error("Failed to add recognition")

# ------------------------- Leaderboard -------------------------
def show_leaderboard_page(user):
    st.header("🏅 Leaderboard")
    # get rows from backend
    rows = DB.get_leaderboard(50) if hasattr(DB, "get_leaderboard") else []
    if not rows:
        st.info("No leaderboard data")
        return

    # rows may be: (eid, name, points)  OR (eid, name, activity, points) OR (name, activity, points)
    try:
        df = pd.DataFrame(rows)
        if df.shape[1] == 3:
            # try detect whether first column is int (employee_id) or name
            if isinstance(df.iloc[0,0], int):
                df.columns = ["Employee ID","Employee","Points"]
                # add a fictional activity column for display (so UI looks nice)
                df["Activity"] = df["Employee"].apply(lambda x: random.choice([
                    "Q1 Sales Topper","Best Peer Support","Innovation Sprint Winner","Customer Delight Award"
                ]))
            else:
                # assume (Employee, Activity, Points)
                df.columns = ["Employee","Activity","Points"]
        elif df.shape[1] == 4:
            df.columns = ["Employee ID","Employee","Activity","Points"]
        else:
            # fallback: convert all to strings
            df = df.astype(str)
            df.columns = [f"col{i}" for i in range(df.shape[1])]
            # try to select last two columns as points and maybe activity
            if df.shape[1] >= 3:
                df = df.rename(columns={df.columns[-1]: "Points", df.columns[-2]: "Activity"})
        # ensure Activity and Points exist for display
        cols_to_show = [c for c in ["Employee","Activity","Points"] if c in df.columns]
        st.dataframe(df[cols_to_show].sort_values("Points", ascending=False), use_container_width=True)
    except Exception as e:
        st.error("Failed to render leaderboard.")
        print("Leaderboard render error:", e)

# ------------------------- Analytics page (HR only) -------------------------
def show_analytics_page(user):
    st.header("📊 Workforce Analytics (HR)")
    rd = DB.get_role_distribution()
    dd = DB.get_department_distribution()
    gd = DB.get_gender_distribution()
    if rd:
        df_r = pd.DataFrame(rd, columns=["Role","Count"])
        st.plotly_chart(px.pie(df_r, names="Role", values="Count", title="Roles distribution"), use_container_width=True)
    if dd:
        df_d = pd.DataFrame(dd, columns=["Department","Count"])
        st.plotly_chart(px.bar(df_d, x="Department", y="Count", title="Department distribution"), use_container_width=True)
    if gd:
        df_g = pd.DataFrame(gd, columns=["Gender","Count"])
        st.plotly_chart(px.bar(df_g, x="Gender", y="Count", title="Gender distribution"), use_container_width=True)

# ------------------------- Reports page -------------------------
def show_reports_page(user):
    st.header("📑 Performance Reports")
    role = user.get("role_name","").lower()

    if role in ["hr","manager"] or (DB.demo and role in ["hr","manager"]):
        emps = DB.get_all_employees()
        df_emp = pd.DataFrame(emps, columns=["ID","First","Last","Email","Job Title","Department","Manager ID","Role"])
        pick = st.selectbox("Select employee", df_emp.apply(lambda r: f"{r['ID']} — {r['First']} {r['Last']}", axis=1).tolist())
        eid = int(pick.split(" — ")[0]) if pick else user["employee_id"]
    else:
        eid = user["employee_id"]

    st.subheader("Goals & Progress")
    try:
        report = DB.get_employee_report(eid)
    except Exception:
        report = {"goals": [], "tasks": [], "feedback": []}

    goals = report.get("goals", [])
    tasks = report.get("tasks", [])
    feedbacks = report.get("feedback", [])

    if goals:
        df_goals = pd.DataFrame(goals, columns=["Goal ID","Goal","Due Date","Status","Approved By","Approved Date"])
        st.dataframe(df_goals, use_container_width=True)
    else:
        st.info("No goals available for this employee.")

    st.subheader("Tasks")
    if tasks:
        df_tasks = pd.DataFrame(tasks, columns=["Task ID","Goal ID","Description","Due Date","Status","Approved By"])
        st.dataframe(df_tasks, use_container_width=True)
    else:
        st.info("No tasks available for this employee.")

    st.subheader("Feedback")
    if feedbacks:
        df_fb = pd.DataFrame(feedbacks, columns=["Date","From","Comments"])
        st.dataframe(df_fb, use_container_width=True)
    else:
        st.info("No feedback available.")

# ------------------------- App main -------------------------
def main():
    if not st.session_state.logged_in:
        login_form()
        return

    user = st.session_state.user
    choice = sidebar_menu(user)
    if choice == "Logout":
        st.session_state.logged_in = False
        st.session_state.user = None
        st.experimental_rerun()
        return

    try:
        if choice == "Dashboard":
            show_dashboard(user)
        elif choice == "Goals":
            show_goals_page(user)
        elif choice == "Feedback":
            show_feedback_page(user)
        elif choice == "Recognition":
            show_recognition_page(user)
        elif choice == "Leaderboard":
            show_leaderboard_page(user)
        elif choice == "Workforce Analytics":
            show_analytics_page(user)
        elif choice == "Reports":
            show_reports_page(user)
        else:
            st.info("Select a menu option.")
    except Exception as e:
        st.error("An error occurred. See terminal or debug output.")
        print("App error:", e)

if __name__ == "__main__":
    main()

