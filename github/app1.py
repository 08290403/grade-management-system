import pymysql
from flask import Flask, request, jsonify
import csv
from io import StringIO

app = Flask(__name__)

# ---------------------- 1. 数据库连接配置 ----------------------
def get_db_connection():
    connection = pymysql.connect(
        host='localhost',        # 本地MySQL（EC2自身）
        user='grade_user',       # 刚才创建的MySQL用户
        password='Grade@123',    # 对应的密码
        database='grade_system', # 业务数据库名
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor  # 返回字典格式结果
    )
    return connection

# ---------------------- 2. 教师上传CSV成绩→存入数据库 ----------------------
@app.route('/upload/grade', methods=['POST'])
def upload_grade():
    # 1. 获取前端上传的CSV文件
    if 'file' not in request.files:
        return jsonify({'error': '未上传CSV文件'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400
    
    # 2. 解析CSV内容
    csv_data = file.stream.read().decode('utf-8')
    csv_reader = csv.DictReader(StringIO(csv_data))  # 假设CSV首行为字段名（如student_id,student_name,subject,score）
    
    # 3. 连接数据库并插入数据
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            # 遍历CSV每行数据，插入到student_grades表
            for row in csv_reader:
                sql = """
                    INSERT INTO student_grades (teacher_id, student_id, student_name, subject, score)
                    VALUES (%s, %s, %s, %s, %s)
                """
                # 需从前端获取teacher_id（如通过登录态），这里暂用固定值示例，实际需修改
                cursor.execute(sql, ('teacher_001', row['student_id'], row['student_name'], row['subject'], row['score']))
        connection.commit()  # 提交事务
        return jsonify({'success': '成绩上传成功', 'count': len(list(csv_reader))}), 200
    except Exception as e:
        if connection:
            connection.rollback()  # 出错回滚
        return jsonify({'error': f'上传失败：{str(e)}'}), 500
    finally:
        if connection:
            connection.close()  # 关闭数据库连接

# ---------------------- 3. 学生查询成绩（示例接口） ----------------------
@app.route('/query/grade', methods=['GET'])
def query_grade():
    student_id = request.args.get('student_id')  # 从前端获取学生学号
    if not student_id:
        return jsonify({'error': '需传入学生学号'}), 400
    
    connection = None
    try:
        connection = get_db_connection()
        with connection.cursor() as cursor:
            sql = "SELECT subject, score, upload_time FROM student_grades WHERE student_id = %s"
            cursor.execute(sql, (student_id,))
            grades = cursor.fetchall()  # 获取所有匹配的成绩数据
        return jsonify({'student_id': student_id, 'grades': grades}), 200
    except Exception as e:
        return jsonify({'error': f'查询失败：{str(e)}'}), 500
    finally:
        if connection:
            connection.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)