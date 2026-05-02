"""
健康习题生成模块
用于生成健康知识选择题和检查用户答案
"""
import random
from typing import List, Dict, Any


def generate_health_quiz(difficulty: str = "中等", num_questions: int = 3) -> List[Dict[str, Any]]:
    """
    生成健康知识选择题
    
    参数:
        difficulty: 题目难度（简单/中等/困难）
        num_questions: 题目数量
        
    返回:
        题目列表，每个题目包含id、question、options和correct_answer
    """
    # 题库
    question_bank = {
        "简单": [
            {
                "question": "下列哪种食物富含维生素C？",
                "options": ["苹果", "香蕉", "橙子", "葡萄"],
                "correct_answer": 2
            },
            {
                "question": "成年人每天应该喝多少水？",
                "options": ["500毫升", "1000毫升", "1500-2000毫升", "3000毫升以上"],
                "correct_answer": 2
            },
            {
                "question": "正常成年人的心率范围是多少？",
                "options": ["40-60次/分钟", "60-100次/分钟", "100-120次/分钟", "120-140次/分钟"],
                "correct_answer": 1
            }
        ],
        "中等": [
            {
                "question": "下列哪种运动属于有氧运动？",
                "options": ["举重", "短跑", "游泳", "俯卧撑"],
                "correct_answer": 2
            },
            {
                "question": "人体最主要的能量来源是什么？",
                "options": ["蛋白质", "脂肪", "碳水化合物", "维生素"],
                "correct_answer": 2
            },
            {
                "question": "正常成年人的血压范围是多少？",
                "options": ["收缩压90-140mmHg，舒张压60-90mmHg", "收缩压80-120mmHg，舒张压50-80mmHg", "收缩压100-150mmHg，舒张压70-100mmHg", "收缩压110-160mmHg，舒张压80-110mmHg"],
                "correct_answer": 0
            }
        ],
        "困难": [
            {
                "question": "下列哪种维生素缺乏会导致夜盲症？",
                "options": ["维生素A", "维生素B1", "维生素C", "维生素D"],
                "correct_answer": 0
            },
            {
                "question": "人体最大的器官是什么？",
                "options": ["肝脏", "心脏", "皮肤", "大脑"],
                "correct_answer": 2
            },
            {
                "question": "下列哪种疾病是由病毒引起的？",
                "options": ["肺结核", "肺炎", "流感", "食物中毒"],
                "correct_answer": 2
            }
        ]
    }
    
    # 根据难度选择题目
    if difficulty not in question_bank:
        difficulty = "中等"
    
    questions = question_bank[difficulty]
    
    # 随机选择题目
    selected_questions = random.sample(questions, min(num_questions, len(questions)))
    
    # 添加题目ID
    for i, q in enumerate(selected_questions):
        q["id"] = i + 1
    
    return selected_questions


def check_user_answers(answers: List[Dict[str, int]]) -> Dict[str, Any]:
    """
    检查用户答案并计算得分
    
    参数:
        answers: 用户答案列表，每个答案包含question_id和selected_answer
        
    返回:
        包含得分、总题数、正确题数、错误题数和详细结果的字典
    """
    # 这里简化处理，实际项目中应该根据题目ID从数据库或缓存中获取正确答案
    # 为了演示，我们使用一个固定的答案映射
    correct_answers = {
        1: 2,  # 简单题1
        2: 2,  # 简单题2
        3: 1,  # 简单题3
        4: 2,  # 中等题1
        5: 2,  # 中等题2
        6: 0,  # 中等题3
        7: 0,  # 困难题1
        8: 2,  # 困难题2
        9: 2   # 困难题3
    }
    
    total_questions = len(answers)
    correct_count = 0
    detailed_results = []
    
    for answer in answers:
        question_id = answer.get("question_id")
        selected_answer = answer.get("selected_answer")
        correct_answer = correct_answers.get(question_id, -1)
        
        is_correct = selected_answer == correct_answer
        if is_correct:
            correct_count += 1
        
        detailed_results.append({
            "question_id": question_id,
            "selected_answer": selected_answer,
            "correct_answer": correct_answer,
            "is_correct": is_correct
        })
    
    score = int((correct_count / total_questions) * 100) if total_questions > 0 else 0
    
    return {
        "score": score,
        "total_questions": total_questions,
        "correct_count": correct_count,
        "wrong_count": total_questions - correct_count,
        "detailed_results": detailed_results
    }