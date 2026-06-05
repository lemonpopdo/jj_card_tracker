"""
斗地主合法牌型判断和纠正

合法牌型：
- 单张: 1张
- 对子: 2张相同
- 三条: 3张相同
- 三带一: 3+1
- 三带二: 3+2（对子）
- 顺子: 5+张连续（3-A，不含2和王）
- 连对: 3+对连续对子（如334455）
- 飞机: 2+组连续三条（如333444，可带翅膀）
- 炸弹: 4张相同
- 火箭: 大小王
- 四带二: 4+2（两张或两对）

用途：
1. 校验识别结果是否合法
2. 如果不合法，尝试纠正（去掉多余的误识别牌）
"""
from collections import Counter


# 点数顺序值（用于判断连续）
RANK_VALUE = {
    '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14, '2': 15,
    'X': 16, 'D': 17
}


def is_valid_play(cards):
    """
    判断一组牌是否是合法牌型
    cards: 字符串如 "KKK6" 或 "34567"
    返回: (是否合法, 牌型名称)
    """
    if not cards:
        return False, ""
    
    n = len(cards)
    counter = Counter(cards)
    counts = sorted(counter.values(), reverse=True)
    unique = len(counter)
    
    # 单张
    if n == 1:
        return True, "单张"
    
    # 对子
    if n == 2 and counts == [2]:
        return True, "对子"
    
    # 火箭（大小王）
    if n == 2 and set(cards) == {'X', 'D'}:
        return True, "火箭"
    
    # 三条
    if n == 3 and counts == [3]:
        return True, "三条"
    
    # 炸弹
    if n == 4 and counts == [4]:
        return True, "炸弹"
    
    # 三带一
    if n == 4 and counts == [3, 1]:
        return True, "三带一"
    
    # 三带二（带对子）
    if n == 5 and counts == [3, 2]:
        return True, "三带二"
    
    # 顺子（5张及以上连续，不含2和王）
    if n >= 5 and all(c == 1 for c in counts):
        if is_straight(counter):
            return True, "顺子"
    
    # 连对（3对及以上连续对子）
    if n >= 6 and n % 2 == 0 and all(c == 2 for c in counts):
        if is_straight(counter, required_count=2):
            return True, "连对"
    
    # 飞机不带（2组及以上连续三条）
    if n >= 6 and n % 3 == 0 and all(c == 3 for c in counts):
        if is_straight(counter, required_count=3):
            return True, "飞机"
    
    # 飞机带单（如333444+5+6）
    if n >= 8 and n % 4 == 0:
        triples = [r for r, c in counter.items() if c == 3]
        singles = [r for r, c in counter.items() if c != 3]
        if len(triples) >= 2 and len(triples) == len(singles):
            triple_counter = {r: 3 for r in triples}
            if is_straight(Counter(triple_counter), required_count=3):
                return True, "飞机带单"
    
    # 飞机带对（如333444+55+66）
    if n >= 10 and n % 5 == 0:
        triples = [r for r, c in counter.items() if c == 3]
        pairs = [r for r, c in counter.items() if c == 2]
        if len(triples) >= 2 and len(triples) == len(pairs):
            triple_counter = {r: 3 for r in triples}
            if is_straight(Counter(triple_counter), required_count=3):
                return True, "飞机带对"
    
    # 四带二单
    if n == 6 and counts == [4, 1, 1]:
        return True, "四带二单"
    
    # 四带二对
    if n == 8 and counts == [4, 2, 2]:
        return True, "四带二对"
    
    return False, ""


def is_straight(counter, required_count=1):
    """判断是否是连续的（顺子/连对/飞机）"""
    ranks = list(counter.keys())
    
    # 顺子不能包含2和王
    if any(r in ranks for r in ['2', 'X', 'D']):
        return False
    
    # 检查每个牌的数量是否符合要求
    if not all(counter[r] == required_count for r in ranks):
        return False
    
    # 检查是否连续
    values = sorted([RANK_VALUE[r] for r in ranks])
    for i in range(1, len(values)):
        if values[i] - values[i-1] != 1:
            return False
    
    return True


def correct_play(cards):
    """
    尝试纠正不合法的识别结果
    
    优先级：
    1. 补1张牌（漏识别更常见）
    2. 改1张为相邻点数
    3. 去掉1张牌
    4. 去掉2张牌
    
    返回: (纠正后的牌, 牌型名称, 是否做了纠正)
    """
    valid, type_name = is_valid_play(cards)
    if valid:
        return cards, type_name, False
    
    n = len(cards)
    rank_order = '3456789TJQKA2'
    
    # 策略1: 补1张牌（优先补已有的牌）
    existing_ranks = set(cards)
    for r in list(existing_ranks) + list(rank_order):
        added = cards + r
        valid, type_name = is_valid_play(added)
        if valid:
            return added, type_name, True
    
    # 策略2: 改1张为相邻点数
    for i in range(n):
        orig = cards[i]
        idx = rank_order.find(orig)
        if idx < 0:
            continue
        for delta in [-1, 1]:
            new_idx = idx + delta
            if 0 <= new_idx < len(rank_order):
                modified = cards[:i] + rank_order[new_idx] + cards[i+1:]
                valid, type_name = is_valid_play(modified)
                if valid:
                    return modified, type_name, True
    
    # 策略3: 去掉1张牌
    for i in range(n):
        reduced = cards[:i] + cards[i+1:]
        valid, type_name = is_valid_play(reduced)
        if valid:
            return reduced, type_name, True
    
    # 策略4: 去掉2张牌
    if n >= 4:
        for i in range(n):
            for j in range(i+1, n):
                reduced = cards[:i] + cards[i+1:j] + cards[j+1:]
                valid, type_name = is_valid_play(reduced)
                if valid:
                    return reduced, type_name, True
    
    return cards, "未知", False


def sort_cards_str(cards):
    """按点数排序"""
    order = 'DX2AKQJT9876543'
    return ''.join(sorted(cards, key=lambda c: order.index(c) if c in order else 99))


# 测试
if __name__ == "__main__":
    test_cases = [
        "K",        # 单张
        "KK",       # 对子
        "KKK",      # 三条
        "KKK6",     # 三带一
        "KKK66",    # 三带二
        "34567",    # 顺子
        "334455",   # 连对
        "333444",   # 飞机
        "KKKK",     # 炸弹
        "XD",       # 火箭
        "88766",    # 不合法 → 尝试纠正
        "KQJJ533",  # 不合法 → 尝试纠正
        "QJT98",    # 顺子
        "T987654",  # 顺子
    ]
    
    for cards in test_cases:
        valid, type_name = is_valid_play(cards)
        if valid:
            print(f"  {sort_cards_str(cards):>10} → ✓ {type_name}")
        else:
            corrected, ctype, fixed = correct_play(cards)
            if fixed:
                print(f"  {sort_cards_str(cards):>10} → ✗ 纠正为 {sort_cards_str(corrected)} ({ctype})")
            else:
                print(f"  {sort_cards_str(cards):>10} → ✗ 无法纠正")
