import csv
from pathlib import Path

from .model import LABELS

CROPS = {
    "Apple": "苹果", "Blueberry": "蓝莓", "Cherry_(including_sour)": "樱桃",
    "Corn_(maize)": "玉米", "Grape": "葡萄", "Orange": "甜橙", "Peach": "桃",
    "Pepper,_bell": "甜椒", "Potato": "马铃薯", "Raspberry": "树莓",
    "Soybean": "大豆", "Squash": "南瓜", "Strawberry": "草莓", "Tomato": "番茄",
}
RETAKE = "请在自然光下补拍一张对焦清楚的单叶近照，尽量包含整片叶子和病斑。"


def load_entries():
    with Path(__file__).with_name("knowledge.tsv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source, delimiter="\t"))
    diseases = {row["label"]: row for row in rows}
    expected = {label for label in LABELS if not label.endswith("___healthy")}
    if len(rows) != len(diseases) or set(diseases) != expected:
        raise RuntimeError("知识库中的受害类别必须与训练标签逐一对应。")
    catalog = {}
    for label, class_id in sorted(LABELS.items(), key=lambda item: item[1]):
        species, condition = label.split("___", maxsplit=1)
        healthy = condition == "healthy"
        crop = CROPS[species]
        row = {
            "name": "健康叶片",
            "symptoms": f"健康的{crop}叶片通常叶色均匀，叶面没有明显病斑或黄化。",
            "cause": "叶绿素使叶片呈绿色，叶色均匀、没有明显病斑是健康叶片的常见特征。",
            "conditions": "适宜的光照和水分有助于维持叶片正常生长。",
            "next_step": "先看新叶有无黄化、卷曲，再翻看叶背有无斑点或虫体。",
            "source": "PlantVillage 数据集",
            "url": "https://huggingface.co/datasets/sdmlai/plantvillage",
        } if healthy else diseases[label]
        catalog[class_id] = {
            "class_id": class_id,
            "label": label,
            "crop": crop,
            "name": row["name"],
            "healthy": healthy,
            "symptoms": row["symptoms"],
            "cause": row["cause"],
            "conditions": row["conditions"],
            "next_step": row["next_step"],
            "sources": [{"title": row["source"], "url": row["url"]}],
        }
    return catalog


entries = load_entries()


# Each case pairs a gallery question with a short answer for offline use.
CASES = {
    0: ("和苹果锈病怎么区分？", "黑星病多为橄榄绿至褐色斑点，锈病偏鲜黄或橙色，后期叶背还可见细管状结构。"),
    1: ("黑腐病和黑星病怎么区分？", "黑腐病的斑点常呈浅心深边的蛙眼状，黑星病的斑点偏橄榄褐色，边缘像羽毛。"),
    2: ("橙色斑点和黑星病怎么区分？", "锈病的斑点偏黄橙色，黑星病多为橄榄绿至褐色，边缘可呈羽状。"),
    5: ("白粉和叶面灰尘怎么分？", "对比嫩叶和周围叶片，看白色覆盖是否呈斑块并伴随嫩叶卷曲，别只凭白色判断。"),
    7: ("和玉米大斑病怎么分？", "灰斑病的斑块像被叶脉框住的长方形，大斑病的斑块更像两端收窄的雪茄。"),
    8: ("褐色小点和灰斑病怎么分？", "普通锈病多见散生的小疱斑，灰斑病常沿叶脉形成长方形斑块。"),
    9: ("长条斑就是大斑病吗？", "还要看轮廓。两端收窄、形似雪茄更符合大斑病，沿叶脉呈长方形更符合灰斑病。"),
    11: ("葡萄叶有褐斑就能认定是黑腐病吗？", "褐斑也见于叶斑病，斑内细小黑点和果粒干缩更有助于辨别黑腐病。"),
    12: ("什么样的纹路才算虎斑？", "把叶脉当作分界线，沿叶脉间寻找成条排列、深浅相间的黄褐色区域。"),
    13: ("怎么和葡萄黑腐病区分？", "叶斑病可见深褐斑扩大、叶片早落，黑腐病还要留意斑内黑点和果粒干缩。"),
    15: ("为什么要沿主叶脉对折比较？", "用主叶脉作中线，能更直观地看出两侧黄绿斑驳的位置和形状是否对称。"),
    16: ("叶子上的洞怎么和虫咬区分？", "看孔边有没有坏死斑，再找附近尚未穿孔的角状小斑。两者同时出现更支持病斑脱落。"),
    18: ("叶面有水珠时怎么避免看错？", "等水珠自然干后再拍同一位置，比较小点是否仍留在叶片组织上。"),
    20: ("马铃薯早疫病和晚疫病怎么分？", "早疫病常见同心轮纹，晚疫病多见不规则大斑，叶背斑缘有时可见白色霉层。"),
    21: ("晚疫病和早疫病哪个有轮纹？", "同心轮纹更符合早疫病，晚疫病更常见不规则的水渍状或深褐色大斑。"),
    25: ("怎么排除照片反光造成的白斑？", "换个角度重拍，反光会随角度移动，真正的白斑仍在叶片原来的位置。"),
    26: ("叶缘发焦就一定是叶焦病吗？", "单看焦边不够，还要找深紫色小斑以及多个斑点连成片的痕迹。"),
    28: ("和番茄斑枯病怎么区分？", "细菌性斑点病初期常呈水渍状，斑枯病的小圆斑常是浅心深边，中心有时有黑点。"),
    29: ("早疫病和晚疫病怎么分？", "早疫病常见同心轮纹，晚疫病多为不规则大斑，叶背斑缘有时有白色霉层。"),
    30: ("晚疫病和叶霉病的霉层有何不同？", "晚疫病的白色霉层多在斑缘，叶霉病的橄榄褐色绒层常对应叶面黄斑。"),
    31: ("叶背的霉层和晚疫病怎么分？", "叶霉病多为黄斑背面的橄榄褐色绒层，晚疫病常在大斑边缘出现白色霉层。"),
    32: ("小圆斑和早疫病怎么分？", "斑枯病常有许多浅心深边的小圆斑，早疫病更突出的是同心轮纹。"),
    33: ("叶背的细丝怎么拍清楚？", "用侧光照亮叶背，把焦点放在叶脉附近的细丝上，避开正面闪光。"),
    34: ("有同心轮纹就是靶斑病吗？", "早疫病也会出现同心轮纹。可对比老叶是否先受损、斑周是否黄化。"),
    35: ("和番茄花叶病怎么分？", "黄化曲叶病常见新叶边缘黄化上卷，花叶病更突出的是深浅绿相间的斑驳。"),
    36: ("叶片卷曲就是花叶病吗？", "卷曲也见于黄化曲叶病，花叶病更值得关注的是叶面深浅绿相间的斑驳。"),
}


def study_examples(entry):
    if entry["healthy"]:
        return {
            "一片叶子健康，整株就健康吗？": "一片叶子只代表局部，还要对比不同枝条的新叶、老叶和整株长势。",
            "新叶比老叶浅，正常吗？": "新叶展开时颜色偏浅很常见，留意它长大后是否逐渐转绿。",
            "怎样选一片叶子做对照？": "选同一植株上叶龄、受光位置相近且外观正常的叶片，放在相同光线下比较。",
        }
    question, answer = CASES[entry["class_id"]]
    return {
        question: answer,
        "怎么判断异常范围在扩大？": "固定角度拍同一片叶子，用叶脉作参照，比较异常区域的边界有没有向外移动。",
        "只能拍两张照片，怎么拍？": "第一张拍整株，保留异常叶片的位置；第二张拍异常处特写，带上与正常组织交界的部分。",
    }


# Choose the smallest relevant part of the entry for both online and offline answers.
INTENTS = [
    ("用药", ("用药", "什么药", "哪种药", "喷药", "剂量", "农药", "药剂", "配药")),
    ("传播", ("传播", "传染")),
    ("观察", ("观察", "检查", "下一步", "怎么看", "看哪里")),
    ("条件", ("条件", "环境", "季节", "什么时候")),
    ("成因", ("为什么", "为啥", "原因", "为何", "病因", "怎么会", "引起", "导致", "形成")),
    ("影响", ("影响", "后果", "危害", "严重吗")),
    ("养护", ("怎么办", "怎么治", "处理", "如何防", "防治", "预防", "治疗", "养护")),
    ("特征", ("症状", "表现", "特征", "病斑", "介绍", "样子")),
    ("名称", ("什么病", "是什么", "哪种病", "叫什么")),
]


def focus(question, entry):
    intent = next((key for key, words in INTENTS if any(w in question for w in words)), "其他")
    name = entry["crop"] + "健康叶片" if entry["healthy"] else entry["name"]
    examples = study_examples(entry)
    if question in examples:
        return name, "场景问答", examples[question]
    facts = {
        "名称": name + "。",
        "成因": entry["cause"],
        "条件": entry["conditions"],
        "特征": entry["symptoms"] if entry["healthy"] else name + "的典型表现是" + entry["symptoms"],
        "观察": entry["next_step"],
        "影响": entry["symptoms"],
        "养护": entry["conditions"] if entry["healthy"] else entry["next_step"],
    }
    return name, intent, facts.get(intent)


def answer_question(question, entry, status):
    if status == "uncertain":
        return {"status": "uncertain", "answer": RETAKE, "sources": []}
    name, intent, body = focus(question, entry)
    if body is None:
        reply = {"用药": "请向当地植保人员核对用药方案。",
                 "传播": "请查阅图鉴下方的植保资料了解传播途径。"}.get(intent, "你想了解哪种叶片变化？")
        return {"status": "out_of_scope", "answer": reply, "sources": entry["sources"]}
    if intent == "名称" and status != "study":
        body = "识别结果为" + body
    return {"status": "answered", "answer": body, "sources": entry["sources"]}
