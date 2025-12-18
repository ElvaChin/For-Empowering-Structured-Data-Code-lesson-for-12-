# 将原始数据结合prompt转成jsonl文件，用于后续batch批处理
import json
import pandas as pd

# === 1️⃣ 读取输入 Excel 文件 ===
input_path = "./原始数据.xlsx"   # 你的输入文件
output_path = "./请求数据.jsonl"  # 输出文件

df = pd.read_excel(input_path)

print(f"读取到 {len(df)} 条记录。")

# === 2️⃣ 系统提示词 ===
system_prompt = """你是医学信息抽取专家。
请从文本中提取以下健康特征，并返回JSON，格式如下：
{
  "type": "object",
  "properties": {
    "id": {"type": "number"},
    "allergy": {"type": "integer"},
    "smoking": {"type": "integer"},
    "drinking": {"type": "integer"},
    "hypertension": {"type": "integer"},
    "diabetes": {"type": "integer"},
    "hyperlipidemia": {"type": "integer"},
    "tumor": {"type": "integer"}
  },
  "required": ["id", "allergy", "smoking", "drinking", "hypertension", "diabetes", "hyperlipidemia", "tumor"]
}
规则：
- id: 患者主索引，数字类型
- allergy: 有过敏史则描述具体过敏源，无过敏史或未提及为0
- smoking: 有吸烟史为1，无吸烟史或未提及为0
- drinking: 有饮酒史为1，无饮酒史或未提及为0
- hypertension: 有高血压病史为1，无高血压病史或未提及为0
- diabetes: 有糖尿病病史为1，无糖尿病病史或未提及为0
- hyperlipidemia: 有高血脂病史为1，无高血脂病史或未提及为0
- tumor: 有肿瘤病史为1，无肿瘤病史或未提及为0
- 不要添加额外字段
- 输出JSON严格按照上述格式
- 如果信息不明确，不要猜测。
"""
def clean_text(val):
    """去除NaN、None、空字符串、'nan'等伪空值"""
    if val is None:
        return ""
    s = str(val).strip()
    if s.lower() in ["", "nan", "none", "null", "n/a"]:
        return ""
    return s
# === 3️⃣ 生成 JSONL ===
lines = []

for i, row in df.iterrows():
    pid = row.get("患者主索引")
    zhusu_text = clean_text(row.get("疾病描述"))

    if not pid:
        print(f"⚠️ 第 {i+1} 条缺少 患者主索引，已跳过。")
        continue

    if pd.isna(zhusu_text) or str(zhusu_text).strip() == "":
        print(f"⚠️ 第 {i+1} 条 患者 {pid} 的 疾病描述 内容为空，已跳过。")
        continue

    user_prompt = (
        f"患者索引：{pid}\n"
        f"请从以下文本中提取健康特征：{zhusu_text}\n"
    )

    req = {
        "custom_id": f"request-{i+1}",
        "method": "POST",
        "url": "/v4/chat/completions",
        "body": {
            "model": "glm-4-air",  # 模型名称可按需替换
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"}
        }
    }

    lines.append(json.dumps(req, ensure_ascii=False))

# === 4️⃣ 写出 JSONL 文件 ===
with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"✅ 已生成 {output_path}，共 {len(lines)} 条请求。")
