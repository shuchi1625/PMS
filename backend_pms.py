import random
from datetime import date, timedelta, datetime
from contextlib import contextmanager

# Try to import psycopg2; if not available or connection fails, fallback to demo mode
try:
    import psycopg2
    from psycopg2 import sql
except Exception:
    psycopg2 = None

DB_HOST = "localhost"
DB_NAME = "PMS"
DB_USER = "postgres"
DB_PASSWORD = "@rSHUCHI16"
DB_PORT = "5432"

class PerformanceDB:
    def __init__(self):
        self.demo = False
        self.conn = None
        self.cur = None

        if psycopg2 is None:
            # psycopg2 not installed: force demo
            self._init_demo()
            return

        try:
            self.conn = psycopg2.connect(
                host=DB_HOST, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, port=DB_PORT
            )
            self.conn.autocommit = True
            self.cur = self.conn.cursor()
            # create safe schema if missing
            self._create_tables()
            # seed sample data if missing
            self._seed_sample_data()
        except Exception as e:
            # fallback: demo mode
            print("Postgres connection failed, falling back to demo mode. Error:", e)
            self._init_demo()

    # -------------------------
    # Demo mode (in-memory)
    # -------------------------
    def _init_demo(self):
        self.demo = True
        # employees dataframe-like list of dicts
        self.employees = []
        # create small set of managers first
        self._demo_seed_data()
        print("Running in demo mode (no DB). Use shuchi@example.com / 1623 (HR) or emp4@example.com / 1234 (employee)")

    def _demo_seed_data(self):
        # roles mapping
        self.roles = {"HR": 1, "Manager": 2, "Employee": 3}
        # fixed HR and 2 managers
        fixed = [
            ("Shuchi","Sharma","shuchi@example.com","1623","HR Manager","Human Resources","HR", None),
            ("Govind","Kumar","govind@example.com","1623","Senior Software Engineer","Engineering","Manager","shuchi@example.com"),
            ("Neha","Jain","neha@example.com","1623","Marketing Lead","Marketing","Manager","shuchi@example.com"),
        ]
        self.employees = []
        next_id = 1
        email_to_id = {}
        for first,last,email,pwd,job,dept,role,manager_email in fixed:
            role_id = self.roles.get(role, 3)
            mgr_id = None
            if manager_email:
                # manager not yet inserted? refer to HR id (1)
                mgr_id = 1
            rec = {
                "employee_id": next_id,
                "first_name": first,
                "last_name": last,
                "email": email,
                "password": pwd,
                "job_title": job,
                "department": dept,
                "role_name": role,
                "role_id": role_id,
                "manager_id": mgr_id,
                "gender": random.choice(["Male","Female"])
            }
            email_to_id[email] = next_id
            self.employees.append(rec)
            next_id += 1

        # add many employees up to 50
        for i in range(4, 51):
            first = f"Emp{i}"
            last = f"Last{i}"
            email = f"emp{i}@example.com"
            pwd = "1234"
            dept = random.choice(["HR","IT","Finance","Sales","Product","Engineering","Marketing"])
            role_name = "Employee"
            role_id = self.roles["Employee"]
            manager_id = random.choice([2,3,1])
            rec = {
                "employee_id": next_id,
                "first_name": first,
                "last_name": last,
                "email": email,
                "password": pwd,
                "job_title": f"{role_name} Role",
                "department": dept,
                "role_name": role_name,
                "role_id": role_id,
                "manager_id": manager_id,
                "gender": random.choice(["Male","Female","Other"])
            }
            self.employees.append(rec)
            next_id += 1

        # goals (employee_goals)
        self.goals = []
        gid = 1
        for emp in self.employees:
            # 1-2 goals
            for g in range(random.randint(1,2)):
                self.goals.append({
                    "goal_id": gid,
                    "employee_id": emp["employee_id"],
                    "goal_description": f"Complete task {g+1} for {emp['first_name']}",
                    "due_date": (date.today() + timedelta(days=random.randint(3,45))),
                    "status": random.choice(["Not Started","In Progress","Completed"]),
                    "is_smart": random.choice([True, False]),
                    "approved_by": random.choice([1,2,3]),
                    "approved_date": date.today() if random.random() < 0.4 else None
                })
                gid += 1

        # tasks (new demo structure)
        self.tasks = []
        tid = 1
        # Create a few demo tasks per goal randomly
        for g in random.sample(self.goals, min(40, len(self.goals))):
            for t in range(random.randint(0,2)):
                status = random.choice(["Draft","In Progress","Completed","Cancelled"])
                approved_by = None
                approved_date = None
                if status in ["In Progress","Completed"] and random.random() < 0.6:
                    approved_by = random.choice([1,2,3])
                    approved_date = date.today() - timedelta(days=random.randint(0,5))
                self.tasks.append({
                    "task_id": tid,
                    "goal_id": g["goal_id"],
                    "employee_id": g["employee_id"],
                    "description": f"Demo task {t+1} for goal {g['goal_id']}",
                    "due_date": (g["due_date"] - timedelta(days=random.randint(0,2))) if g.get("due_date") else (date.today()+timedelta(days=7)),
                    "status": status,
                    "approved_by": approved_by,
                    "approved_date": approved_date,
                    "created_at": datetime.now()
                })
                tid += 1

        # feedback
        self.feedback = []
        fid = 1
        for i, e in enumerate(self.employees[:30]):
            to_emp = random.choice(self.employees)["employee_id"]
            self.feedback.append({
                "feedback_id": fid,
                "giver_id": e["employee_id"],
                "receiver_id": to_emp,
                "feedback_date": date.today(),
                "comments": f"Great collaboration by {e['first_name']}",
                "is_public": False
            })
            fid += 1

        # rewards (recognition)
        self.rewards = []
        rid = 1
        for e in random.sample(self.employees, min(20, len(self.employees))):
            self.rewards.append({
                "reward_id": rid,
                "employee_id": e["employee_id"],
                "reward_date": date.today(),
                "reward_type": random.choice(["Spot Award","Team Player","Top Performer"]),
                "description": f"For outstanding work on project {random.randint(1,10)}"
            })
            rid += 1

        # development plans
        self.dev_plans = []
        pid = 1
        # optional notifications
        self.notifications = [
            {"notif_id": 1, "employee_id": 1, "message": "Submit self review by Sept 15", "is_read": False}
        ]

    # -----------------------
    # If real DB: create schema
    # -----------------------
    def _create_tables(self):
        if self.demo:
            return
        queries = [
            # roles
            """
            CREATE TABLE IF NOT EXISTS roles (
                role_id SERIAL PRIMARY KEY,
                role_name VARCHAR(50) UNIQUE NOT NULL
            );
            """,
            # employees
            """
            CREATE TABLE IF NOT EXISTS employees (
                employee_id SERIAL PRIMARY KEY,
                first_name VARCHAR(255),
                last_name VARCHAR(255),
                email VARCHAR(255) UNIQUE,
                job_title VARCHAR(255),
                department VARCHAR(255),
                password VARCHAR(255),
                manager_id INT REFERENCES employees(employee_id),
                role_id INT REFERENCES roles(role_id),
                gender VARCHAR(20),
                birthdate DATE
            );
            """,
            # performance_reviews
            """
            CREATE TABLE IF NOT EXISTS performance_reviews (
                review_id SERIAL PRIMARY KEY,
                employee_id INT REFERENCES employees(employee_id),
                review_date DATE,
                reviewer_id INT REFERENCES employees(employee_id),
                overall_rating DECIMAL(3,1),
                comments TEXT,
                is_self_assessment BOOLEAN DEFAULT FALSE
            );
            """,
            # employee_goals
            """
            CREATE TABLE IF NOT EXISTS employee_goals (
                goal_id SERIAL PRIMARY KEY,
                employee_id INT REFERENCES employees(employee_id),
                goal_description TEXT,
                due_date DATE,
                status VARCHAR(50),
                is_smart BOOLEAN DEFAULT FALSE,
                approved_by INT REFERENCES employees(employee_id),
                approved_date DATE
            );
            """,
            # feedback
            """
            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id SERIAL PRIMARY KEY,
                giver_id INT REFERENCES employees(employee_id),
                receiver_id INT REFERENCES employees(employee_id),
                feedback_date DATE,
                comments TEXT,
                is_public BOOLEAN DEFAULT FALSE
            );
            """,
            # rewards
            """
            CREATE TABLE IF NOT EXISTS rewards (
                reward_id SERIAL PRIMARY KEY,
                employee_id INT REFERENCES employees(employee_id),
                reward_date DATE,
                reward_type VARCHAR(255),
                description TEXT
            );
            """,
            # development_plans
            """
            CREATE TABLE IF NOT EXISTS development_plans (
                plan_id SERIAL PRIMARY KEY,
                employee_id INT REFERENCES employees(employee_id),
                development_area VARCHAR(255),
                action_plan TEXT,
                status VARCHAR(50)
            );
            """,
            # notifications (optional)
            """
            CREATE TABLE IF NOT EXISTS notifications (
                notif_id SERIAL PRIMARY KEY,
                employee_id INT REFERENCES employees(employee_id),
                message TEXT,
                is_read BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """,
            # tasks (new)
            """
            CREATE TABLE IF NOT EXISTS employee_tasks (
                task_id SERIAL PRIMARY KEY,
                goal_id INT REFERENCES employee_goals(goal_id) ON DELETE CASCADE,
                employee_id INT REFERENCES employees(employee_id),
                description TEXT,
                due_date DATE,
                status VARCHAR(50),
                approved_by INT REFERENCES employees(employee_id),
                approved_date DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        ]
        for q in queries:
            try:
                self.cur.execute(q)
            except Exception as e:
                print("create table error:", e)

    # -----------------------
    # seeding (real DB)
    # -----------------------
    def _seed_sample_data(self):
        if self.demo:
            return
        # roles
        try:
            self.cur.execute("SELECT COUNT(*) FROM roles;")
            count = self.cur.fetchone()[0]
        except Exception:
            count = 0
        if count == 0:
            try:
                self.cur.execute("INSERT INTO roles(role_name) VALUES (%s),(%s),(%s) ON CONFLICT DO NOTHING;", ("Employee","Manager","HR"))
            except Exception:
                pass

        # ensure we have at least 3 base employees (HR + managers) then many employees
        try:
            self.cur.execute("SELECT COUNT(*) FROM employees;")
            emp_count = self.cur.fetchone()[0]
        except Exception:
            emp_count = 0

        if emp_count < 20:
            # fetch role ids
            self.cur.execute("SELECT role_id, role_name FROM roles;")
            role_map = {r[1]: r[0] for r in self.cur.fetchall()}

            # insert HR and two managers first
            fixed = [
                ("Shuchi","Sharma","shuchi@example.com","1623","HR Manager","Human Resources","HR", None),
                ("Govind","Kumar","govind@example.com","1623","Senior Software Engineer","Engineering","Manager", None),
                ("Neha","Jain","neha@example.com","1623","Marketing Lead","Marketing","Manager", None),
            ]
            for first,last,email,pwd,job,dept,role,manager in fixed:
                try:
                    self.cur.execute("""
                        INSERT INTO employees(first_name,last_name,email,password,job_title,department,role_id,manager_id)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (email) DO NOTHING;
                    """, (first,last,email,pwd,job,dept, role_map.get(role), None))
                except Exception:
                    pass

            # now insert more employees up to 50
            self.cur.execute("SELECT employee_id FROM employees;")
            existing_ids = [r[0] for r in self.cur.fetchall()]
            # ensure at least two managers exist as manager pool
            manager_candidates = existing_ids[:3] if existing_ids else []

            # generate rest
            target = 50
            for i in range(1, target+1):
                email = f"emp{i}@example.com"
                first = f"Emp{i}"
                last = f"Last{i}"
                pwd = "1234"
                dept = random.choice(["HR","IT","Finance","Sales","Product","Engineering","Marketing"])
                role_name = "Employee" if i>3 else (["HR","Manager","Manager"][i-1] if i<=3 else "Employee")
                role_id = role_map.get(role_name, role_map.get("Employee"))
                manager_id = random.choice(manager_candidates) if manager_candidates else None
                try:
                    self.cur.execute("""
                        INSERT INTO employees(first_name,last_name,email,password,job_title,department,role_id,manager_id)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (email) DO NOTHING;
                    """, (first,last,email,pwd,f"{role_name} Role",dept,role_id,manager_id))
                except Exception:
                    pass

        # seed goals if empty
        try:
            self.cur.execute("SELECT COUNT(*) FROM employee_goals;")
            c = self.cur.fetchone()[0]
        except Exception:
            c = 0
        if c == 0:
            try:
                self.cur.execute("SELECT employee_id FROM employees;")
                emp_ids = [r[0] for r in self.cur.fetchall()]
                statuses = ["Not Started","In Progress","Completed"]
                for e in emp_ids:
                    for g in range(random.randint(1,2)):
                        goal_desc = f"Demo goal {g+1} for Emp{e}"
                        due = date.today() + timedelta(days=random.randint(3,40))
                        status = random.choice(statuses)
                        is_smart = random.choice([True, False])
                        approved_by = random.choice(emp_ids) if random.random() < 0.3 else None
                        approved_date = date.today() if status == "Completed" else None
                        self.cur.execute("""
                            INSERT INTO employee_goals(employee_id, goal_description, due_date, status, is_smart, approved_by, approved_date)
                            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING;
                        """, (e, goal_desc, due, status, is_smart, approved_by, approved_date))
            except Exception:
                pass

        # seed feedback if empty
        try:
            self.cur.execute("SELECT COUNT(*) FROM feedback;")
            c = self.cur.fetchone()[0]
        except Exception:
            c = 0
        if c == 0:
            try:
                self.cur.execute("SELECT employee_id FROM employees LIMIT 40;")
                emp_ids = [r[0] for r in self.cur.fetchall()]
                for i, e in enumerate(emp_ids):
                    to_e = random.choice(emp_ids)
                    self.cur.execute("""
                        INSERT INTO feedback (giver_id, receiver_id, feedback_date, comments, is_public)
                        VALUES (%s,%s,CURRENT_DATE,%s,%s) ON CONFLICT DO NOTHING;
                    """, (e, to_e, f"Nice job by Emp{e}", False))
            except Exception:
                pass

        # seed rewards if empty
        try:
            self.cur.execute("SELECT COUNT(*) FROM rewards;")
            c = self.cur.fetchone()[0]
        except Exception:
            c = 0
        if c == 0:
            try:
                self.cur.execute("SELECT employee_id FROM employees;")
                emp_ids = [r[0] for r in self.cur.fetchall()]
                for idx, e in enumerate(random.sample(emp_ids, min(len(emp_ids), 20))):
                    self.cur.execute("""
                        INSERT INTO rewards (employee_id, reward_date, reward_type, description)
                        VALUES (%s, CURRENT_DATE, %s, %s) ON CONFLICT DO NOTHING;
                    """, (e, random.choice(["Spot Award","Top Performer","Team Player"]), f"For outstanding result {idx+1}"))
            except Exception:
                pass

        # seed tasks if empty (new)
        try:
            self.cur.execute("SELECT COUNT(*) FROM employee_tasks;")
            c = self.cur.fetchone()[0]
        except Exception:
            c = 0
        if c == 0:
            try:
                # select some goals and create demo tasks
                self.cur.execute("SELECT goal_id, employee_id, due_date FROM employee_goals LIMIT 100;")
                goals = self.cur.fetchall()
                for g in goals:
                    goal_id = g[0]
                    emp_id = g[1]
                    due = g[2] or (date.today() + timedelta(days=7))
                    # 0-2 tasks
                    for _ in range(random.randint(0,2)):
                        status = random.choice(["Draft","In Progress","Completed","Cancelled"])
                        approved_by = None
                        approved_date = None
                        if status in ["In Progress","Completed"] and random.random() < 0.6:
                            self.cur.execute("SELECT employee_id FROM employees ORDER BY random() LIMIT 1;")
                            approved_by = self.cur.fetchone()[0]
                            approved_date = date.today()
                        self.cur.execute("""
                            INSERT INTO employee_tasks(goal_id, employee_id, description, due_date, status, approved_by, approved_date)
                            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING;
                        """, (goal_id, emp_id, f"Demo task for goal {goal_id}", due, status, approved_by, approved_date))
            except Exception:
                pass

    # -----------------------
    # Authentication
    # -----------------------
    def login_employee(self, email, password):
        if self.demo:
            for e in self.employees:
                if e["email"] == email and e["password"] == password:
                    return {
                        "employee_id": e["employee_id"],
                        "first_name": e["first_name"],
                        "last_name": e["last_name"],
                        "email": e["email"],
                        "job_title": e.get("job_title"),
                        "department": e.get("department"),
                        "role_name": e.get("role_name", "Employee"),
                        "role_id": e.get("role_id"),
                        "manager_id": e.get("manager_id")
                    }
            return None

        # real DB
        try:
            self.cur.execute("""
                SELECT e.employee_id, e.first_name, e.last_name, e.email, e.job_title, e.department, r.role_name, e.role_id, e.manager_id
                FROM employees e
                LEFT JOIN roles r ON e.role_id = r.role_id
                WHERE e.email=%s AND e.password=%s;
            """, (email, password))
            row = self.cur.fetchone()
            if not row:
                return None
            return {
                "employee_id": row[0],
                "first_name": row[1],
                "last_name": row[2],
                "email": row[3],
                "job_title": row[4],
                "department": row[5],
                "role_name": row[6] or "Employee",
                "role_id": row[7],
                "manager_id": row[8]
            }
        except Exception as e:
            print("login error", e)
            return None

    # -----------------------
    # Employee listing
    # -----------------------
    def get_all_employees(self):
        if self.demo:
            return [(e["employee_id"], e["first_name"], e["last_name"], e["email"], e["job_title"], e["department"], e["manager_id"], e["role_name"]) for e in self.employees]
        try:
            self.cur.execute("""
                SELECT e.employee_id, e.first_name, e.last_name, e.email, e.job_title, e.department, e.manager_id, COALESCE(r.role_name,'Employee')
                FROM employees e LEFT JOIN roles r ON e.role_id = r.role_id ORDER BY e.employee_id;
            """)
            return self.cur.fetchall()
        except Exception as e:
            print("get_all_employees error", e)
            return []

    # -----------------------
    # Goals
    # -----------------------
    def add_goal(self, employee_id, description, due_date, is_smart=False):
        if self.demo:
            gid = max([g["goal_id"] for g in self.goals]) + 1 if self.goals else 1
            self.goals.append({
                "goal_id": gid, "employee_id": employee_id, "goal_description": description,
                "due_date": due_date, "status": "Not Started", "is_smart": is_smart, "approved_by": None, "approved_date": None
            })
            return True
        try:
            self.cur.execute("""
                INSERT INTO employee_goals (employee_id, goal_description, due_date, status, is_smart)
                VALUES (%s, %s, %s, %s, %s);
            """, (employee_id, description, due_date, "Not Started", is_smart))
            return True
        except Exception as e:
            print("add_goal error", e)
            return False

    def get_employee_goals(self, employee_id):
        if self.demo:
            rows = [ (g["goal_id"], g["goal_description"], g["due_date"], g["status"], g.get("approved_by"), g.get("approved_date")) for g in self.goals if g["employee_id"] == employee_id ]
            return rows
        try:
            self.cur.execute("""
                SELECT goal_id, goal_description, due_date, status, approved_by, approved_date
                FROM employee_goals WHERE employee_id=%s ORDER BY due_date ASC;
            """, (employee_id,))
            return self.cur.fetchall()
        except Exception as e:
            print("get_employee_goals error", e)
            return []

    def get_all_goals(self):
        if self.demo:
            rows = []
            for g in self.goals:
                en = next((e for e in self.employees if e["employee_id"] == g["employee_id"]), None)
                name = f"{en['first_name']} {en['last_name']}" if en else str(g["employee_id"])
                rows.append((name, g["goal_description"], g["due_date"], g["status"]))
            return rows
        try:
            self.cur.execute("""
                SELECT e.first_name||' '||e.last_name AS employee_name, g.goal_description, g.due_date, g.status
                FROM employee_goals g JOIN employees e ON g.employee_id = e.employee_id
                ORDER BY e.last_name, e.first_name;
            """)
            return self.cur.fetchall()
        except Exception as e:
            print("get_all_goals error", e)
            return []

    # -----------------------
    # Tasks (new methods)
    # -----------------------
    def add_task(self, employee_id, goal_id, description, due_date):
        """
        Employee adds a task under a goal. Created with status 'Draft' by default.
        """
        if self.demo:
            tid = max([t["task_id"] for t in self.tasks]) + 1 if self.tasks else 1
            self.tasks.append({
                "task_id": tid,
                "goal_id": goal_id,
                "employee_id": employee_id,
                "description": description,
                "due_date": due_date,
                "status": "Draft",
                "approved_by": None,
                "approved_date": None,
                "created_at": datetime.now()
            })
            return True
        try:
            self.cur.execute("""
                INSERT INTO employee_tasks (goal_id, employee_id, description, due_date, status)
                VALUES (%s,%s,%s,%s,%s);
            """, (goal_id, employee_id, description, due_date, "Draft"))
            return True
        except Exception as e:
            print("add_task error", e)
            return False

    def get_tasks_for_goal(self, goal_id):
        """
        Returns list of tasks for a goal.
        For demo: list of tuples (Task ID, Description, Due Date, Status, Approved By)
        For real DB: same shape.
        """
        if self.demo:
            rows = []
            for t in self.tasks:
                if t["goal_id"] == goal_id:
                    approver = None
                    if t.get("approved_by"):
                        approver_row = next((e for e in self.employees if e["employee_id"] == t["approved_by"]), None)
                        approver = f"{approver_row['first_name']} {approver_row['last_name']}" if approver_row else t.get("approved_by")
                    rows.append((t["task_id"], t["description"], t["due_date"], t["status"], approver))
            return rows
        try:
            self.cur.execute("""
                SELECT task_id, description, due_date, status,
                       (SELECT first_name||' '||last_name FROM employees WHERE employee_id = approved_by) AS approved_by_name
                FROM employee_tasks WHERE goal_id = %s ORDER BY created_at ASC;
            """, (goal_id,))
            return self.cur.fetchall()
        except Exception as e:
            print("get_tasks_for_goal error", e)
            return []

    def approve_task(self, task_id, approver_id):
        """
        Manager approves a task: sets approved_by and status -> 'In Progress' if it was 'Draft'
        """
        if self.demo:
            for t in self.tasks:
                if t["task_id"] == task_id:
                    t["approved_by"] = approver_id
                    t["approved_date"] = date.today()
                    if t["status"] == "Draft":
                        t["status"] = "In Progress"
                    return True
            return False
        try:
            # set approved_by and approved_date, change status if draft
            self.cur.execute("""
                UPDATE employee_tasks
                SET approved_by = %s,
                    approved_date = CURRENT_DATE,
                    status = CASE WHEN status = 'Draft' THEN 'In Progress' ELSE status END
                WHERE task_id = %s;
            """, (approver_id, task_id))
            return True
        except Exception as e:
            print("approve_task error", e)
            return False

    def update_task_status(self, task_id, status):
        """
        Employees update status on their tasks (or manager for others)
        Allowed statuses: Draft, In Progress, Completed, Cancelled
        """
        if self.demo:
            for t in self.tasks:
                if t["task_id"] == task_id:
                    t["status"] = status
                    return True
            return False
        try:
            self.cur.execute("UPDATE employee_tasks SET status = %s WHERE task_id = %s;", (status, task_id))
            return True
        except Exception as e:
            print("update_task_status error", e)
            return False

    # -----------------------
    # Reporting: combine goals, tasks, feedback for an employee
    # -----------------------
    def get_employee_report(self, employee_id):
        """
        Returns a dict: {goals: [...], tasks: [...], feedback: [...]}
        Goal rows: (goal_id, goal_description, due_date, status, approved_by, approved_date)
        Task rows: (task_id, goal_id, description, due_date, status, approved_by_name)
        Feedback rows: (feedback_date, from_name, comments)
        """
        report = {"goals": [], "tasks": [], "feedback": []}
        # goals
        try:
            if self.demo:
                report["goals"] = [ (g["goal_id"], g["goal_description"], g["due_date"], g["status"], g.get("approved_by"), g.get("approved_date")) for g in self.goals if g["employee_id"] == employee_id ]
                report["tasks"] = [ (t["task_id"], t["goal_id"], t["description"], t["due_date"], t["status"], (next((e['first_name']+" "+e['last_name'] for e in self.employees if e["employee_id"]==t["approved_by"]), None))) for t in self.tasks if t["employee_id"] == employee_id ]
                report["feedback"] = []
                for f in self.feedback:
                    if f["receiver_id"] == employee_id:
                        giver = next((e for e in self.employees if e["employee_id"] == f["giver_id"]), None)
                        giver_name = f"{giver['first_name']} {giver['last_name']}" if giver else str(f["giver_id"])
                        report["feedback"].append((f["feedback_date"], giver_name, f["comments"]))
                return report
            else:
                # real DB queries
                self.cur.execute("""
                    SELECT goal_id, goal_description, due_date, status, approved_by, approved_date
                    FROM employee_goals WHERE employee_id = %s ORDER BY due_date;
                """, (employee_id,))
                report["goals"] = self.cur.fetchall()

                self.cur.execute("""
                    SELECT t.task_id, t.goal_id, t.description, t.due_date, t.status,
                           (SELECT first_name||' '||last_name FROM employees WHERE employee_id = t.approved_by) as approved_by_name
                    FROM employee_tasks t
                    WHERE t.employee_id = %s
                    ORDER BY t.created_at;
                """, (employee_id,))
                report["tasks"] = self.cur.fetchall()

                self.cur.execute("""
                    SELECT f.feedback_date, (SELECT first_name||' '||last_name FROM employees WHERE employee_id = f.giver_id) as giver_name, f.comments
                    FROM feedback f
                    WHERE f.receiver_id = %s
                    ORDER BY f.feedback_date DESC;
                """, (employee_id,))
                report["feedback"] = self.cur.fetchall()
                return report
        except Exception as e:
            print("get_employee_report error", e)
            return report

    # -----------------------
    # Feedback
    # -----------------------
    def add_feedback(self, giver_id, receiver_id, comments, is_public=False):
        if self.demo:
            fid = max([f["feedback_id"] for f in self.feedback]) + 1 if self.feedback else 1
            self.feedback.append({"feedback_id": fid, "giver_id": giver_id, "receiver_id": receiver_id, "feedback_date": date.today(), "comments": comments, "is_public": is_public})
            return True
        try:
            self.cur.execute("""
                INSERT INTO feedback (giver_id, receiver_id, feedback_date, comments, is_public)
                VALUES (%s,%s,CURRENT_DATE,%s,%s);
            """, (giver_id, receiver_id, comments, is_public))
            return True
        except Exception as e:
            print("add_feedback error", e)
            return False

    def get_feedback_received(self, receiver_id):
        if self.demo:
            rows = []
            for f in self.feedback:
                if f["receiver_id"] == receiver_id:
                    giver = next((e for e in self.employees if e["employee_id"] == f["giver_id"]), None)
                    giver_name = f"{giver['first_name']} {giver['last_name']}" if giver else str(f["giver_id"])
                    rows.append((f["feedback_date"], giver_name, f["comments"]))
            return rows
        try:
            self.cur.execute("""
                SELECT f.feedback_date, e.first_name, e.last_name, f.comments
                FROM feedback f JOIN employees e ON f.giver_id = e.employee_id
                WHERE f.receiver_id = %s
                ORDER BY f.feedback_date DESC;
            """, (receiver_id,))
            return [ (r[0], f"{r[1]} {r[2]}", r[3]) for r in self.cur.fetchall() ]
        except Exception as e:
            print("get_feedback_received error", e)
            return []

    # -----------------------
    # Recognition / rewards
    # -----------------------
    def add_reward(self, employee_id, reward_type, description):
        if self.demo:
            rid = max([r["reward_id"] for r in self.rewards]) + 1 if self.rewards else 1
            self.rewards.append({"reward_id": rid, "employee_id": employee_id, "reward_date": date.today(), "reward_type": reward_type, "description": description})
            return True
        try:
            self.cur.execute("""
                INSERT INTO rewards (employee_id, reward_date, reward_type, description)
                VALUES (%s, CURRENT_DATE, %s, %s);
            """, (employee_id, reward_type, description))
            return True
        except Exception as e:
            print("add_reward error", e)
            return False

    def get_recognitions(self, limit=10):
        if self.demo:
            rows = []
            sample = sorted(self.rewards, key=lambda r: r["reward_date"], reverse=True)[:limit]
            for r in sample:
                emp = next((e for e in self.employees if e["employee_id"] == r["employee_id"]), None)
                name = f"{emp['first_name']} {emp['last_name']}" if emp else str(r["employee_id"])
                rows.append((name, r["reward_type"], r["description"], r["reward_date"]))
            return rows
        try:
            self.cur.execute("""
                SELECT e.first_name||' '||e.last_name AS employee, r.reward_type, r.description, r.reward_date
                FROM rewards r JOIN employees e ON r.employee_id = e.employee_id
                ORDER BY r.reward_date DESC
                LIMIT %s;
            """, (limit,))
            return self.cur.fetchall()
        except Exception as e:
            print("get_recognitions error", e)
            return []

    def get_leaderboard(self, limit=20):
        """
        Robust leaderboard:
         - If a 'leaderboard' table exists (created by you), use it (employee_id, activity, points).
         - Otherwise fall back to ranking by number of rewards (existing demo/real logic).
        """
        if self.demo:
            # demo: rank by number of rewards
            counts = {}
            for r in self.rewards:
                counts[r["employee_id"]] = counts.get(r["employee_id"], 0) + 1
            items = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:limit]
            rows = []
            for eid, pts in items:
                emp = next((e for e in self.employees if e["employee_id"] == eid), None)
                name = f"{emp['first_name']} {emp['last_name']}" if emp else str(eid)
                rows.append((eid, name, pts))
            return rows

        try:
            # detect if leaderboard table exists
            self.cur.execute("SELECT to_regclass('public.leaderboard');")
            exists = self.cur.fetchone()[0]
            if exists:
                # If leaderboard table exists, assume it has columns: employee_id, activity, points
                self.cur.execute("""
                    SELECT l.employee_id, e.first_name||' '||e.last_name AS name, l.activity, l.points
                    FROM leaderboard l
                    JOIN employees e ON l.employee_id = e.employee_id
                    ORDER BY l.points DESC
                    LIMIT %s;
                """, (limit,))
                rows = self.cur.fetchall()
                return rows

            # fallback: use rewards counts
            self.cur.execute("""
                SELECT e.employee_id, e.first_name||' '||e.last_name AS name, COUNT(r.reward_id) as points
                FROM rewards r JOIN employees e ON r.employee_id = e.employee_id
                GROUP BY e.employee_id, name
                ORDER BY points DESC LIMIT %s;
            """, (limit,))
            return self.cur.fetchall()
        except Exception as e:
            print("get_leaderboard error", e)
            return []

    # -----------------------
    # Analytics helpers
    # -----------------------
    def get_role_distribution(self):
        if self.demo:
            from collections import Counter
            cnt = Counter([e["role_name"] for e in self.employees])
            return list(cnt.items())
        try:
            self.cur.execute("""SELECT COALESCE(r.role_name,'Unknown') as role, COUNT(*) FROM employees e LEFT JOIN roles r ON e.role_id=r.role_id GROUP BY r.role_name;""")
            return self.cur.fetchall()
        except Exception as e:
            print("get_role_distribution error", e)
            return []

    def get_department_distribution(self):
        if self.demo:
            from collections import Counter
            cnt = Counter([e["department"] or "Unknown" for e in self.employees])
            return list(cnt.items())
        try:
            self.cur.execute("SELECT COALESCE(department,'Unknown') as department, COUNT(*) FROM employees GROUP BY department;")
            return self.cur.fetchall()
        except Exception as e:
            print("get_department_distribution error", e)
            return []

    def get_gender_distribution(self):
        if self.demo:
            from collections import Counter
            cnt = Counter([e.get("gender","Unknown") for e in self.employees])
            return list(cnt.items())
        try:
            # check if gender column exists
            self.cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name='employees' AND column_name='gender';")
            if self.cur.fetchone():
                self.cur.execute("SELECT gender, COUNT(*) FROM employees GROUP BY gender;")
                return self.cur.fetchall()
            else:
                # fabricate
                self.cur.execute("SELECT COUNT(*) FROM employees;")
                total = self.cur.fetchone()[0]
                m = max(1, int(total*0.55)); f = max(1, int(total*0.40)); o = max(0, total-m-f)
                out = []
                if m: out.append(("Male", m))
                if f: out.append(("Female", f))
                if o: out.append(("Other", o))
                return out
        except Exception as e:
            print("get_gender_distribution error", e)
            return []

    # notifications
    def get_notifications_for_employee(self, employee_id, limit=10):
        if self.demo:
            return [n for n in getattr(self, "notifications", []) if n["employee_id"] == employee_id][:limit]
        try:
            self.cur.execute("SELECT message, is_read, created_at FROM notifications WHERE employee_id=%s ORDER BY created_at DESC LIMIT %s;", (employee_id, limit))
            return self.cur.fetchall()
        except Exception:
            return []

    # close
    def close(self):
        if not self.demo and self.cur:
            self.cur.close()
        if self.conn:
            self.conn.close()

# If module run directly for quick manual testing
if __name__ == "__main__":
    db = PerformanceDB()
    print("Demo mode:", db.demo)
    if db.demo:
        print("Demo employees:", len(db.employees))
        # sample show tasks for goal 1 if exists
        if db.goals:
            print("Sample goal:", db.goals[0])
            print("Tasks for sample goal:", db.get_tasks_for_goal(db.goals[0]["goal_id"]))
    else:
        print("Real DB connected")
        print("Employees count:", len(db.get_all_employees()))