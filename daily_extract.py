#!/usr/bin/env python3
"""
技术支持问答每日增量提取
使用飞书官方 SDK 调用 IM API
"""
import json
import re
import os
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import lark_oapi as lark
from lark_oapi.api.im.v1 import ListMessageRequest

# 配置
OUTPUT_DIR = Path.home() / "客服知识库"
OUTPUT_DIR.mkdir(exist_ok=True)

# 飞书凭证（从环境变量读取）
APP_ID = os.environ.get("FEISHU_APP_ID", "cli_a949633d45789bd8")
APP_SECRET = os.environ.get("FEISHU_APP_SECRET", "8Y5TxE2v3WFmMJ4eVEeYzbJjLVdgDNra")

# 群组配置
CHAT_GROUPS = {
    'CBC004': 'oc_8db7befe45b123b77b958680ed81dcea',
    'CBC006': 'oc_0166622dbb023561e492924a38920c15',
    'CBC008': 'oc_5cc2ded63967c47fd93ea22c1e3e5aeb',
    '多客智能客服': 'oc_37ab045e7c51bd4d78f3f26dccca10d8'
}

def get_lark_client():
    """创建飞书客户端"""
    return lark.Client.builder().app_id(APP_ID).app_secret(APP_SECRET).build()

def extract_sku(text):
    """提取SKU"""
    patterns = [
        r'([A-Z]{1,4}\d{3,4}[-_]\d{3,4})',
        r'([A-Z]{4}\d{4})',
        r'([A-Z]\d{3}[-_]\d{3})',
        r'([A-Z]{3}\d{3})',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return None

def is_tech_question(text):
    """判断是否为技术问题"""
    tech_keywords = [
        '客户反馈', '客户投诉', '客户说', '客户问', '客户智能投诉',
        '故障', '问题', '损坏', '破损', '缺少', '漏水', '缺失', '断裂',
        '不能', '无法', '不工作', '不加热', '不拉纸', '不升温',
        '什么原因', '如何', '怎么', '可以吗', '怎样', '维修', '解决', '处理',
    ]
    non_tech = ['货柜入仓', '货柜盘点', '找货', '配货异常', '要求发', '实际发', '货件', '迟发', '取消']

    for kw in non_tech:
        if kw in text:
            return False
    for kw in tech_keywords:
        if kw in text:
            return True
    return False

def extract_text_from_message(msg):
    """从消息体提取文本"""
    body = msg.body
    msg_type = msg.msg_type
    content = ''

    try:
        if msg_type == 'text':
            content_json = json.loads(body.content)
            content = content_json.get('text', '')
        elif msg_type == 'post':
            content_json = json.loads(body.content)
            text_parts = []
            for section in content_json.get('content', []):
                for element in section:
                    if element.get('tag') == 'text':
                        text_parts.append(element.get('text', ''))
            content = ' '.join(text_parts)
    except:
        pass

    return content

def fetch_recent_messages(client, chat_id, hours=24):
    """获取最近N小时的消息"""
    cutoff_time = int((datetime.now() - timedelta(hours=hours)).timestamp() * 1000)

    request = ListMessageRequest.builder() \
        .container_id_type("chat") \
        .container_id(chat_id) \
        .page_size(50) \
        .sort_type("ByCreateTimeDesc") \
        .build()

    messages = []
    while True:
        response = client.im.v1.message.list(request)

        if not response.success():
            print(f"  ⚠️  获取消息失败: {response.code} - {response.msg}")
            break

        for msg in response.data.items or []:
            create_time = int(msg.create_time)
            if create_time < cutoff_time:
                return messages  # 已经超出时间范围，停止
            messages.append(msg)

        if not response.data.has_more:
            break

        request = ListMessageRequest.builder() \
            .container_id_type("chat") \
            .container_id(chat_id) \
            .page_size(50) \
            .sort_type("ByCreateTimeDesc") \
            .page_token(response.data.page_token) \
            .build()

    return messages

def extract_daily_tech_questions():
    """提取每日新增技术问题"""
    print("=" * 80)
    print(f"📅 每日增量提取 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 80)
    print()

    client = get_lark_client()
    all_tech_questions = []

    for group_name, chat_id in CHAT_GROUPS.items():
        print(f"📂 提取群组: {group_name}")

        messages = fetch_recent_messages(client, chat_id, hours=24)
        print(f"  获取到 {len(messages)} 条最近消息")

        tech_count = 0
        for msg in messages:
            content = extract_text_from_message(msg)
            if not content or len(content) < 10:
                continue

            if is_tech_question(content):
                sku = extract_sku(content)
                if sku:
                    tech_count += 1
                    all_tech_questions.append({
                        'group': group_name,
                        'sku': sku,
                        'question': content[:200],
                        'message_id': msg.message_id,
                        'thread_id': msg.thread_id or None,
                        'create_time': msg.create_time,
                        'has_thread': bool(msg.thread_id)
                    })

        print(f"  ✅ 识别到 {tech_count} 个技术问题")
        print()

    # 保存结果
    today = datetime.now().strftime('%Y%m%d')
    output_file = OUTPUT_DIR / f"daily_tech_questions_{today}.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'date': datetime.now().strftime('%Y-%m-%d'),
            'extraction_time': datetime.now().isoformat(),
            'count': len(all_tech_questions),
            'questions': all_tech_questions
        }, f, ensure_ascii=False, indent=2)

    print("=" * 80)
    print(f"✅ 每日提取完成!")
    print(f"  新增技术问题: {len(all_tech_questions)} 个")
    print(f"  保存位置: {output_file}")
    print("=" * 80)

    return all_tech_questions

if __name__ == "__main__":
    try:
        extract_daily_tech_questions()
    except Exception as e:
        print(f"❌ 提取失败: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)
