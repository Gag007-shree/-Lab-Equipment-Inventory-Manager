
import os
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import check_password_hash
from config import get_db_connection

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM admin WHERE username = %s",
                (username,)
            )

            admin = cursor.fetchone()

            cursor.close()
            connection.close()

            if admin and check_password_hash(admin["password"], password):
                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                error="Invalid username or password"
            )

        except Exception as e:
            return render_template(
                "login.html",
                error=f"Database error: {e}"
            )

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM laboratories")
        total_labs = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM equipment")
        total_equipment = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM equipment
            WHERE availability_status = 'Available'
        """)
        available = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM equipment
            WHERE availability_status = 'Issued'
        """)
        issued = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM equipment
            WHERE equipment_condition != 'Good'
        """)
        damaged = cursor.fetchone()["total"]

        cursor.close()
        connection.close()

        return render_template(
            "dashboard.html",
            username=session["admin_username"],
            total_labs=total_labs,
            total_equipment=total_equipment,
            available=available,
            issued=issued,
            damaged=damaged
        )

    except Exception as e:
        return f"Dashboard error: {e}"


# LABORATORY MANAGEMENT

@app.route("/laboratories")
def laboratories():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM laboratories ORDER BY lab_id")
    labs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("laboratories.html", labs=labs)


@app.route("/add-lab", methods=["GET", "POST"])
def add_lab():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        lab_name = request.form["lab_name"]
        location = request.form["location"]
        description = request.form["description"]

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                """INSERT INTO laboratories
                (lab_name, location, description)
                VALUES (%s, %s, %s)""",
                (lab_name, location, description)
            )

            connection.commit()
            cursor.close()
            connection.close()

            return redirect(url_for("laboratories"))

        except Exception as e:
            return render_template("add_lab.html", error=str(e))

    return render_template("add_lab.html")


@app.route("/edit-lab/<int:lab_id>", methods=["GET", "POST"])
def edit_lab(lab_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        lab_name = request.form["lab_name"]
        location = request.form["location"]
        description = request.form["description"]

        try:
            cursor.execute(
                """UPDATE laboratories
                SET lab_name=%s, location=%s, description=%s
                WHERE lab_id=%s""",
                (lab_name, location, description, lab_id)
            )

            connection.commit()
            cursor.close()
            connection.close()

            return redirect(url_for("laboratories"))

        except Exception as e:
            cursor.close()
            connection.close()
            return f"Error updating laboratory: {e}"

    cursor.execute(
        "SELECT * FROM laboratories WHERE lab_id=%s",
        (lab_id,)
    )

    lab = cursor.fetchone()

    cursor.close()
    connection.close()

    if not lab:
        return "Laboratory not found", 404

    return render_template("edit_lab.html", lab=lab)


@app.route("/delete-lab/<int:lab_id>", methods=["POST"])
def delete_lab(lab_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM laboratories WHERE lab_id=%s",
            (lab_id,)
        )

        connection.commit()

        cursor.close()
        connection.close()

        return redirect(url_for("laboratories"))

    except Exception:
        connection.rollback()
        cursor.close()
        connection.close()

        return (
            "Cannot delete this laboratory because equipment "
            "is assigned to it. Move or remove that equipment first.",
            400
        )

# EQUIPMENT MANAGEMENT

@app.route("/equipment")
def equipment():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    search = request.args.get("search", "")
    condition = request.args.get("condition", "")
    status = request.args.get("status", "")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT equipment.*, laboratories.lab_name
        FROM equipment
        JOIN laboratories
        ON equipment.lab_id = laboratories.lab_id
        WHERE (
            equipment.equipment_id LIKE %s
            OR equipment.equipment_name LIKE %s
            OR laboratories.lab_name LIKE %s
        )
    """

    search_value = "%" + search + "%"

    values = [search_value, search_value, search_value]

    if condition:
        query += " AND equipment.equipment_condition = %s"
        values.append(condition)

    if status:
        query += " AND equipment.availability_status = %s"
        values.append(status)

    query += " ORDER BY equipment.equipment_id"

    cursor.execute(query, tuple(values))

    equipment_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "equipment.html",
        equipment_list=equipment_list,
        search=search,
        condition=condition,
        status=status
    )


@app.route("/add-equipment", methods=["GET", "POST"])
def add_equipment():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM laboratories")
    labs = cursor.fetchall()

    cursor.close()
    connection.close()

    if request.method == "POST":

        equipment_id = request.form["equipment_id"]
        equipment_name = request.form["equipment_name"]
        category = request.form["category"]
        model_number = request.form["model_number"]
        serial_number = request.form["serial_number"]
        lab_id = request.form["lab_id"]
        purchase_date = request.form["purchase_date"]
        purchase_price = request.form["purchase_price"]
        equipment_condition = request.form["equipment_condition"]
        availability_status = request.form["availability_status"]
        description = request.form["description"]

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO equipment (
                    equipment_id, equipment_name, category,
                    model_number, serial_number, lab_id,
                    purchase_date, purchase_price,
                    equipment_condition, availability_status,
                    description
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                equipment_id, equipment_name, category,
                model_number, serial_number, lab_id,
                purchase_date or None,
                purchase_price or None,
                equipment_condition, availability_status,
                description
            ))

            connection.commit()
            cursor.close()
            connection.close()

            return redirect(url_for("equipment"))

        except Exception as e:
            cursor.close()
            connection.close()

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM laboratories")
            labs = cursor.fetchall()
            cursor.close()
            connection.close()

            return render_template(
                "add_equipment.html",
                labs=labs,
                error=str(e)
            )

    return render_template("add_equipment.html", labs=labs)


@app.route("/edit-equipment/<equipment_id>", methods=["GET", "POST"])
def edit_equipment(equipment_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        equipment_name = request.form["equipment_name"]
        category = request.form["category"]
        model_number = request.form["model_number"]
        serial_number = request.form["serial_number"]
        lab_id = request.form["lab_id"]
        purchase_date = request.form["purchase_date"]
        purchase_price = request.form["purchase_price"]
        equipment_condition = request.form["equipment_condition"]
        availability_status = request.form["availability_status"]
        description = request.form["description"]

        try:
            cursor.execute("""
                UPDATE equipment
                SET equipment_name=%s,
                    category=%s,
                    model_number=%s,
                    serial_number=%s,
                    lab_id=%s,
                    purchase_date=%s,
                    purchase_price=%s,
                    equipment_condition=%s,
                    availability_status=%s,
                    description=%s
                WHERE equipment_id=%s
            """, (
                equipment_name, category, model_number,
                serial_number, lab_id,
                purchase_date or None,
                purchase_price or None,
                equipment_condition, availability_status,
                description, equipment_id
            ))

            connection.commit()
            cursor.close()
            connection.close()

            return redirect(url_for("equipment"))

        except Exception as e:
            cursor.close()
            connection.close()
            return f"Error updating equipment: {e}"

    cursor.execute(
        "SELECT * FROM equipment WHERE equipment_id=%s",
        (equipment_id,)
    )
    item = cursor.fetchone()

    cursor.execute("SELECT * FROM laboratories")
    labs = cursor.fetchall()

    cursor.close()
    connection.close()

    if not item:
        return "Equipment not found", 404

    return render_template(
        "edit_equipment.html",
        item=item,
        labs=labs
    )


@app.route("/delete-equipment/<equipment_id>", methods=["POST"])
def delete_equipment(equipment_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM equipment WHERE equipment_id=%s",
            (equipment_id,)
        )

        connection.commit()
        cursor.close()
        connection.close()

        return redirect(url_for("equipment"))

    except Exception as e:
        connection.rollback()
        cursor.close()
        connection.close()
        return f"Error deleting equipment: {e}"
    # BORROWER MANAGEMENT

@app.route("/borrowers")
def borrowers():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM borrowers
        ORDER BY borrower_id
    """)

    borrower_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "borrowers.html",
        borrower_list=borrower_list
    )


@app.route("/add-borrower", methods=["GET", "POST"])
def add_borrower():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        college_id = request.form["college_id"]
        borrower_name = request.form["borrower_name"]
        borrower_type = request.form["borrower_type"]
        department = request.form["department"]
        contact_number = request.form["contact_number"]

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO borrowers (
                    college_id,
                    borrower_name,
                    borrower_type,
                    department,
                    contact_number
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                college_id,
                borrower_name,
                borrower_type,
                department,
                contact_number
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect(url_for("borrowers"))

        except Exception as e:
            connection.rollback()
            cursor.close()
            connection.close()

            return f"Error adding borrower: {e}"

    return render_template("add_borrower.html")


@app.route("/edit-borrower/<int:borrower_id>", methods=["GET", "POST"])
def edit_borrower(borrower_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        college_id = request.form["college_id"]
        borrower_name = request.form["borrower_name"]
        borrower_type = request.form["borrower_type"]
        department = request.form["department"]
        contact_number = request.form["contact_number"]

        try:
            cursor.execute("""
                UPDATE borrowers
                SET college_id = %s,
                    borrower_name = %s,
                    borrower_type = %s,
                    department = %s,
                    contact_number = %s
                WHERE borrower_id = %s
            """, (
                college_id,
                borrower_name,
                borrower_type,
                department,
                contact_number,
                borrower_id
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect(url_for("borrowers"))

        except Exception as e:
            connection.rollback()
            cursor.close()
            connection.close()

            return f"Error updating borrower: {e}"

    cursor.execute(
        "SELECT * FROM borrowers WHERE borrower_id = %s",
        (borrower_id,)
    )

    borrower = cursor.fetchone()

    cursor.close()
    connection.close()

    if borrower is None:
        return "Borrower not found."

    return render_template(
        "edit_borrower.html",
        borrower=borrower
    )


@app.route("/delete-borrower/<int:borrower_id>", methods=["POST"])
def delete_borrower(borrower_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM borrowers WHERE borrower_id = %s",
            (borrower_id,)
        )

        connection.commit()

    except Exception as e:
        connection.rollback()
        cursor.close()
        connection.close()

        return f"Error deleting borrower: {e}"

    cursor.close()
    connection.close()

    return redirect(url_for("borrowers"))
# ISSUE AND RETURN MANAGEMENT

@app.route("/issues")
def issues():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            issue_records.*,
            equipment.equipment_name,
            borrowers.borrower_name,
            borrowers.college_id
        FROM issue_records
        JOIN equipment
            ON issue_records.equipment_id = equipment.equipment_id
        JOIN borrowers
            ON issue_records.borrower_id = borrowers.borrower_id
        ORDER BY issue_records.issue_id DESC
    """)

    issue_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "issues.html",
        issue_list=issue_list
    )


@app.route("/issue-equipment", methods=["GET", "POST"])
def issue_equipment():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        equipment_id = request.form["equipment_id"]
        borrower_id = request.form["borrower_id"]
        issue_date = request.form["issue_date"]
        expected_return_date = request.form["expected_return_date"]

        try:
            if expected_return_date < issue_date:
                raise ValueError(
                    "Expected return date cannot be before issue date."
                )

            # Lock the equipment row while checking its status.
            cursor.execute("""
                SELECT equipment_condition, availability_status
                FROM equipment
                WHERE equipment_id = %s
                FOR UPDATE
            """, (equipment_id,))

            equipment = cursor.fetchone()

            if not equipment:
                raise ValueError("Equipment not found.")

            if equipment["equipment_condition"] != "Good":
                raise ValueError("Only equipment in Good condition can be issued.")

            if equipment["availability_status"] != "Available":
                raise ValueError("This equipment is not available.")

            cursor.execute("""
                INSERT INTO issue_records (
                    equipment_id,
                    borrower_id,
                    issue_date,
                    expected_return_date,
                    issue_status
                )
                VALUES (%s, %s, %s, %s, 'Issued')
            """, (
                equipment_id,
                borrower_id,
                issue_date,
                expected_return_date
            ))

            cursor.execute("""
                UPDATE equipment
                SET availability_status = 'Issued'
                WHERE equipment_id = %s
            """, (equipment_id,))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect(url_for("issues"))

        except Exception as e:
            connection.rollback()
            cursor.close()
            connection.close()

            return f"Error issuing equipment: {e}"

    cursor.execute("""
        SELECT equipment_id, equipment_name
        FROM equipment
        WHERE equipment_condition = 'Good'
        AND availability_status = 'Available'
        ORDER BY equipment_id
    """)

    equipment_list = cursor.fetchall()

    cursor.execute("""
        SELECT borrower_id, borrower_name, college_id
        FROM borrowers
        ORDER BY borrower_name
    """)

    borrower_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "issue_equipment.html",
        equipment_list=equipment_list,
        borrower_list=borrower_list
    )
@app.route("/return-equipment/<int:issue_id>", methods=["POST"])
def return_equipment(issue_id):

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT equipment_id
            FROM issue_records
            WHERE issue_id = %s
            AND issue_status = 'Issued'
            FOR UPDATE
        """, (issue_id,))

        issue = cursor.fetchone()

        if not issue:
            raise ValueError("Active issue record not found.")

        equipment_id = issue["equipment_id"]

        cursor.execute("""
            SELECT equipment_condition
            FROM equipment
            WHERE equipment_id = %s
            FOR UPDATE
        """, (equipment_id,))

        equipment = cursor.fetchone()

        if not equipment:
            raise ValueError("Equipment not found.")

        cursor.execute("""
            UPDATE issue_records
            SET actual_return_date = CURDATE(),
                issue_status = 'Returned'
            WHERE issue_id = %s
        """, (issue_id,))

        if equipment["equipment_condition"] == "Good":
            new_status = "Available"
        else:
            new_status = "Unavailable"

        cursor.execute("""
            UPDATE equipment
            SET availability_status = %s
            WHERE equipment_id = %s
        """, (new_status, equipment_id))

        connection.commit()

    except Exception as e:
        connection.rollback()
        cursor.close()
        connection.close()

        return f"Error returning equipment: {e}"

    cursor.close()
    connection.close()

    return redirect(url_for("issues"))
# REPORTS

@app.route("/reports")
def reports():

    if "admin_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Equipment condition summary
    cursor.execute("""
        SELECT equipment_condition, COUNT(*) AS total
        FROM equipment
        GROUP BY equipment_condition
    """)

    condition_summary = cursor.fetchall()

    # Equipment availability summary
    cursor.execute("""
        SELECT availability_status, COUNT(*) AS total
        FROM equipment
        GROUP BY availability_status
    """)

    availability_summary = cursor.fetchall()

    # Currently issued equipment
    cursor.execute("""
        SELECT
            issue_records.*,
            equipment.equipment_name,
            borrowers.borrower_name
        FROM issue_records
        JOIN equipment
            ON issue_records.equipment_id = equipment.equipment_id
        JOIN borrowers
            ON issue_records.borrower_id = borrowers.borrower_id
        WHERE issue_records.issue_status = 'Issued'
        ORDER BY issue_records.expected_return_date
    """)

    active_issues = cursor.fetchall()

    # Overdue equipment
    cursor.execute("""
        SELECT
            issue_records.*,
            equipment.equipment_name,
            borrowers.borrower_name
        FROM issue_records
        JOIN equipment
            ON issue_records.equipment_id = equipment.equipment_id
        JOIN borrowers
            ON issue_records.borrower_id = borrowers.borrower_id
        WHERE issue_records.issue_status = 'Issued'
        AND issue_records.expected_return_date < CURDATE()
        ORDER BY issue_records.expected_return_date
    """)

    overdue_issues = cursor.fetchall()

    # Complete issue history
    cursor.execute("""
        SELECT
            issue_records.*,
            equipment.equipment_name,
            borrowers.borrower_name
        FROM issue_records
        JOIN equipment
            ON issue_records.equipment_id = equipment.equipment_id
        JOIN borrowers
            ON issue_records.borrower_id = borrowers.borrower_id
        ORDER BY issue_records.issue_id DESC
    """)

    issue_history = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "reports.html",
        condition_summary=condition_summary,
        availability_summary=availability_summary,
        active_issues=active_issues,
        overdue_issues=overdue_issues,
        issue_history=issue_history
    )
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
