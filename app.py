from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('db/students_new.db')
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


@app.route('/')
def landing():
    conn = get_db_connection()
    total_students = conn.execute('SELECT COUNT(*) FROM student_table').fetchone()[0]
    total_courses = conn.execute('SELECT COUNT(*) FROM courses').fetchone()[0]
    avg_score = conn.execute('SELECT AVG(Score) FROM student_result').fetchone()[0]
    conn.close()

    avg_score = round(avg_score, 1) if avg_score is not None else 0
    return render_template(
        'landing.html',
        total_students=total_students,
        total_courses=total_courses,
        avg_score=avg_score
    )


@app.route('/courses', methods=['GET', 'POST'])
def courses():
    conn = get_db_connection()

    if request.method == 'POST':
        course_code = request.form['Course_Code'].strip()
        course_name = request.form['Course_Name'].strip()
        credits = request.form['Credits']
        instructor = request.form['Instructor'].strip()

        if course_code and course_name and instructor:
            conn.execute('''
                INSERT OR IGNORE INTO courses (Course_Code, Course_Name, Credits, Instructor)
                VALUES (?, ?, ?, ?)
            ''', (course_code, course_name, credits, instructor))
            conn.commit()
        conn.close()
        return redirect(url_for('courses'))

    selected_course_id = request.args.get('course_id', type=int)
    all_courses = conn.execute('SELECT * FROM courses ORDER BY Course_Code').fetchall()

    selected_course = None
    course_results = []
    if selected_course_id:
        selected_course = conn.execute(
            'SELECT * FROM courses WHERE Id = ?', (selected_course_id,)
        ).fetchone()
        course_results = conn.execute('''
            SELECT
                sr.Id AS Result_Id,
                s.Student_Id,
                s.Student_Name,
                s.Major,
                sr.Score,
                sr.Grade
            FROM student_result sr
            JOIN student_table s ON sr.Student_Id_Ref = s.Id
            WHERE sr.Course_Id_Ref = ?
            ORDER BY sr.Score DESC
        ''', (selected_course_id,)).fetchall()

    conn.close()
    return render_template(
        'courses.html',
        course_list=all_courses,
        selected_course=selected_course,
        course_results=course_results
    )


@app.route('/results', methods=['GET', 'POST'])
@app.route('/students', methods=['GET', 'POST'])
def results():
    conn = get_db_connection()

    if request.method == 'POST':
        action = request.form.get('action')
        result_id = request.form.get('result_id')

        # Allow adding a new student directly or picking an existing student
        existing_student_ref = request.form.get('Student_Id_Ref')
        new_student_code = request.form.get('New_Student_Id', '').strip()
        new_student_name = request.form.get('New_Student_Name', '').strip()
        new_student_major = request.form.get('New_Student_Major', '').strip()

        course_ref = request.form['Course_Id_Ref']
        score = int(request.form['Score'])
        grade = request.form['Grade']

        if new_student_code and new_student_name and new_student_major:
            conn.execute('''
                INSERT OR IGNORE INTO student_table (Student_Id, Student_Name, Major)
                VALUES (?, ?, ?)
            ''', (new_student_code, new_student_name, new_student_major))
            student_row = conn.execute(
                'SELECT Id FROM student_table WHERE Student_Id = ?', (new_student_code,)
            ).fetchone()
            student_ref = student_row['Id']
        else:
            student_ref = existing_student_ref

        if action == 'update' and result_id:
            conn.execute('''
                UPDATE student_result
                SET Student_Id_Ref = ?, Course_Id_Ref = ?, Score = ?, Grade = ?
                WHERE Id = ?
            ''', (student_ref, course_ref, score, grade, result_id))
        else:
            conn.execute('''
                INSERT INTO student_result (Student_Id_Ref, Course_Id_Ref, Score, Grade)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(Student_Id_Ref, Course_Id_Ref)
                DO UPDATE SET Score = excluded.Score, Grade = excluded.Grade
            ''', (student_ref, course_ref, score, grade))

        conn.commit()
        conn.close()
        return redirect(url_for('results'))

    edit_id = request.args.get('edit_id', type=int)
    result_to_edit = None
    if edit_id:
        result_to_edit = conn.execute(
            'SELECT * FROM student_result WHERE Id = ?', (edit_id,)
        ).fetchone()

    students_dropdown = conn.execute(
        'SELECT * FROM student_table ORDER BY Student_Name'
    ).fetchall()
    courses_dropdown = conn.execute(
        'SELECT * FROM courses ORDER BY Course_Code'
    ).fetchall()

    results_rows = conn.execute('''
        SELECT
            sr.Id AS Result_Id,
            sr.Student_Id_Ref,
            sr.Course_Id_Ref,
            s.Student_Id,
            s.Student_Name,
            s.Major,
            c.Course_Code,
            c.Course_Name,
            sr.Score,
            sr.Grade
        FROM student_result sr
        JOIN student_table s ON sr.Student_Id_Ref = s.Id
        JOIN courses c ON sr.Course_Id_Ref = c.Id
        ORDER BY sr.Id DESC
    ''').fetchall()

    conn.close()
    return render_template(
        'index_SQLiteCRUD.html',
        result_list=results_rows,
        result_to_edit=result_to_edit,
        students_dropdown=students_dropdown,
        courses_dropdown=courses_dropdown
    )


@app.route('/delete/<int:result_id>', methods=['POST'])
def delete_result(result_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM student_result WHERE Id = ?', (result_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('results'))


if __name__ == '__main__':
    app.run(debug=True)