from flask import Flask, request, jsonify
import boto3
from boto3.dynamodb.conditions import Key, Attr
import hashlib

app = Flask(__name__)
dynamodb = boto3.resource('dynamodb')
# 替换为你的DynamoDB表名
users_table = dynamodb.Table('GradeSystemUsers')
grades_table = dynamodb.Table('GradeSystemGrades')

# 哈希密码函数
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# 学生注册接口
@app.route('/register/student', methods=['POST'])
def register_student():
    data = request.json
    student_id = data.get('student_id')
    name = data.get('name')
    class_name = data.get('class_name')
    password = hash_password(data.get('password'))
    
    try:
        users_table.put_item(
            Item={
                'user_id': student_id,
                'name': name,
                'class': class_name,
                'password': password,
                'role': 'student'
            },
            ConditionExpression=Attr('user_id').not_exists()
        )
        return jsonify({'success': True, 'message': '学生注册成功'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'注册失败：{str(e)}'})

# 教师注册接口
@app.route('/register/teacher', methods=['POST'])
def register_teacher():
    data = request.json
    teacher_id = data.get('teacher_id')
    name = data.get('name')
    password = hash_password(data.get('password'))
    
    try:
        users_table.put_item(
            Item={
                'user_id': teacher_id,
                'name': name,
                'password': password,
                'role': 'teacher'
            },
            ConditionExpression=Attr('user_id').not_exists()
        )
        return jsonify({'success': True, 'message': '教师注册成功'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'注册失败：{str(e)}'})

# 学生登录接口
@app.route('/login/student', methods=['POST'])
def login_student():
    data = request.json
    student_id = data.get('student_id')
    password = hash_password(data.get('password'))
    
    response = users_table.get_item(Key={'user_id': student_id})
    if 'Item' in response and response['Item']['password'] == password and response['Item']['role'] == 'student':
        return jsonify({
            'success': True,
            'message': '登录成功',
            'token': student_id,  # 简化示例，实际可使用JWT生成token
            'student_id': student_id
        })
    return jsonify({'success': False, 'message': '账号或密码错误'})

# 教师登录接口
@app.route('/login/teacher', methods=['POST'])
def login_teacher():
    data = request.json
    teacher_id = data.get('teacher_id')
    password = hash_password(data.get('password'))
    
    response = users_table.get_item(Key={'user_id': teacher_id})
    if 'Item' in response and response['Item']['password'] == password and response['Item']['role'] == 'teacher':
        return jsonify({
            'success': True,
            'message': '登录成功',
            'token': teacher_id,
            'teacher_id': teacher_id
        })
    return jsonify({'success': False, 'message': '账号或密码错误'})

# 学生查询成绩接口
@app.route('/query', methods=['GET'])
def query_grades():
    student_id = request.args.get('student_id')
    if not student_id:
        return jsonify({'success': False, 'message': '学生ID不能为空'})
    
    response = grades_table.query(
        KeyConditionExpression=Key('student_id').eq(student_id)
    )
    grades = response.get('Items', [])
    return jsonify({'success': True, 'grades': grades})

# 教师上传成绩接口（简化示例，实际需处理CSV文件）
@app.route('/upload', methods=['POST'])
def upload_grades():
    # 实际场景中需解析上传的CSV文件，这里简化为模拟数据
    data = request.json
    teacher_id = data.get('teacher_id')
    grades = data.get('grades', [])
    
    for grade in grades:
        grades_table.put_item(Item={
            'student_id': grade['student_id'],
            'course': grade['course'],
            'score': grade['score'],
            'start_time': grade['start_time'],
            'end_time': grade['end_time'],
            'uploaded_by': teacher_id
        })
    
    return jsonify({'success': True, 'message': f'成功上传{len(grades)}条成绩记录'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)