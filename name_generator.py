#!/usr/bin/env python3
"""
随机姓名和邮箱生成器
使用 Faker 库生成英国风格的姓名和自定义邮箱

用于 giffgaff 自动化脚本，确保每次下单使用不同的姓名
"""
import random
import re
from typing import Optional
from faker import Faker

# 使用英国本地化，生成地道的英国姓名
fake = Faker('en_GB')


def sanitize_address(address: str) -> str:
    """
    清理地址字符串，只保留 giffgaff 允许的字符
    
    允许的字符: 字母、数字、' - _ , 和空格
    
    Args:
        address: 原始地址字符串
        
    Returns:
        str: 清理后的地址
    """
    # 替换常见的不允许字符
    replacements = {
        '/': '-',      # 斜杠 -> 连字符
        '\\': '-',     # 反斜杠 -> 连字符
        '.': ',',      # 句点 -> 逗号
        '#': '',       # 井号 -> 删除
        '&': 'and',    # & -> and
        '@': 'at',     # @ -> at
        '(': '',       # 括号 -> 删除
        ')': '',
        '[': '',
        ']': '',
        '{': '',
        '}': '',
        ':': '-',      # 冒号 -> 连字符
        ';': ',',      # 分号 -> 逗号
    }
    
    result = address
    for old, new in replacements.items():
        result = result.replace(old, new)
    
    # 只保留允许的字符: 字母、数字、' - _ , 和空格
    result = re.sub(r"[^a-zA-Z0-9'\-_,\s]", '', result)
    
    # 清理多余空格
    result = ' '.join(result.split())
    
    return result


class NameGenerator:
    """随机姓名和邮箱生成器"""
    
    def __init__(self, email_domains=None):
        """
        初始化生成器
        
        Args:
            email_domains: 邮箱域名列表，如 ['gmail.com', 'outlook.com']
        """
        if email_domains is None:
            email_domains = ['gmail.com', 'outlook.com', 'yahoo.com']
        self.email_domains = email_domains
    
    def generate_name(self) -> tuple:
        """
        生成随机姓名
        
        Returns:
            tuple: (first_name, last_name)
        """
        return fake.first_name(), fake.last_name()
    
    def generate_email_local(self, first_name: str, last_name: str) -> str:
        """
        生成邮箱@前面的部分（local part）
        
        组合策略（随机选择）：
        1. firstname.lastname        → john.smith
        2. firstname_lastname        → john_smith  
        3. firstnamelastname         → johnsmith
        4. f.lastname + 数字         → j.smith82
        5. firstname + 随机数字      → john1234
        6. firstname.lastname + 数字 → john.smith42
        7. lastname.firstname        → smith.john
        
        Args:
            first_name: 名字
            last_name: 姓氏
            
        Returns:
            str: 邮箱local part
        """
        first = first_name.lower()
        last = last_name.lower()
        
        # 移除特殊字符（处理如 O'Brien 这类姓氏）
        first = ''.join(c for c in first if c.isalnum())
        last = ''.join(c for c in last if c.isalnum())
        
        strategies = [
            f"{first}.{last}",                              # john.smith
            f"{first}_{last}",                              # john_smith
            f"{first}{last}",                               # johnsmith
            f"{first[0]}.{last}{random.randint(10, 99)}",   # j.smith82
            f"{first}{random.randint(100, 9999)}",          # john1234
            f"{first}.{last}{random.randint(1, 99)}",       # john.smith42
            f"{last}.{first}",                              # smith.john
            f"{first}{last}{random.randint(1, 99)}",        # johnsmith42
            f"{first[0]}{last}{random.randint(10, 99)}",    # jsmith82
        ]
        
        return random.choice(strategies)
    
    def generate_email(self, first_name=None, last_name=None):
        """
        生成完整邮箱地址
        
        Args:
            first_name: 名字（可选，不提供则自动生成）
            last_name: 姓氏（可选，不提供则自动生成）
            
        Returns:
            str: 完整邮箱地址
        """
        if first_name is None or last_name is None:
            first_name, last_name = self.generate_name()
        
        local_part = self.generate_email_local(first_name, last_name)
        domain = random.choice(self.email_domains)
        
        return f"{local_part}@{domain}"
    
    def generate_user_info(self) -> dict:
        """
        生成完整的用户信息（姓名+邮箱）
        
        Returns:
            dict: 包含 first_name, last_name, email 的字典
        """
        first_name, last_name = self.generate_name()
        email = self.generate_email(first_name, last_name)
        
        return {
            'first_name': first_name,
            'last_name': last_name,
            'email': email
        }


# ============= 地址随机化函数 =============

# 常见地址缩写映射（大幅扩展）
ADDRESS_ABBREVIATIONS = {
    # 街道类型
    'Road': ['Road', 'Rd', 'Rd,'],
    'Street': ['Street', 'St', 'Str', 'St,'],
    'Avenue': ['Avenue', 'Ave', 'Av', 'Ave,'],
    'Boulevard': ['Boulevard', 'Blvd', 'Boul', 'Blvd,'],
    'Drive': ['Drive', 'Dr', 'Drv', 'Dr,'],
    'Lane': ['Lane', 'Ln', 'La', 'Ln,'],
    'Court': ['Court', 'Ct', 'Crt', 'Ct,'],
    'Place': ['Place', 'Pl', 'Plc'],
    'Circle': ['Circle', 'Cir', 'Crcl'],
    'Way': ['Way', 'Wy'],
    'Path': ['Path', 'Pth'],
    'Highway': ['Highway', 'Hwy', 'Hiway'],
    'Terrace': ['Terrace', 'Ter', 'Tce'],
    'Crescent': ['Crescent', 'Cres', 'Cr'],
    'Close': ['Close', 'Cl'],
    'Gardens': ['Gardens', 'Gdns', 'Gdn'],
    'Grove': ['Grove', 'Gr', 'Grv'],
    'Square': ['Square', 'Sq'],
    'Parade': ['Parade', 'Pde'],
    'Row': ['Row', 'Rw'],
    
    # 区域/行政单位
    'District': ['District', 'Dist', 'Dt', 'Distr'],
    'Subdistrict': ['Subdistrict', 'Sub-district', 'Subdist', 'Sub Dist', 'SubDist'],
    'Province': ['Province', 'Prov', 'Pr'],
    'Region': ['Region', 'Reg', 'Rgn'],
    'Area': ['Area', 'Ar'],
    'Zone': ['Zone', 'Zn'],
    'Sector': ['Sector', 'Sec', 'Sect'],
    'Quarter': ['Quarter', 'Qtr', 'Qt'],
    'Ward': ['Ward', 'Wd'],
    
    # 建筑相关
    'Building': ['Building', 'Bldg', 'Bld', 'Bl'],
    'Floor': ['Floor', 'Fl', 'Flr', 'F'],
    'Apartment': ['Apartment', 'Apt', 'Ap', 'Apmt'],
    'Suite': ['Suite', 'Ste', 'St', 'S'],
    'Room': ['Room', 'Rm', 'R'],
    'Unit': ['Unit', 'Un', 'Ut'],
    'House': ['House', 'Hse', 'Hs', 'H'],
    'Block': ['Block', 'Blk', 'Bl'],
    'Tower': ['Tower', 'Twr', 'Tw'],
    'Wing': ['Wing', 'Wg', 'W'],
    'Flat': ['Flat', 'Flt', 'Fl'],
    'Office': ['Office', 'Ofc', 'Off'],
    'Shop': ['Shop', 'Shp', 'Sh'],
    'Level': ['Level', 'Lvl', 'Lv', 'L'],
    'Basement': ['Basement', 'Bsmt', 'Bsm', 'B'],
    'Ground': ['Ground', 'Gnd', 'Gr', 'G'],
    'Penthouse': ['Penthouse', 'PH', 'Pth'],
    'Mezzanine': ['Mezzanine', 'Mezz', 'Mz'],
    
    # 泰国地址特有
    'Soi': ['Soi', 'S', 'Soi,'],
    'Moo': ['Moo', 'M', 'Mu'],
    'Thanon': ['Thanon', 'Th', 'Than'],
    'Tambon': ['Tambon', 'T', 'Tmb'],
    'Amphoe': ['Amphoe', 'A', 'Amp'],
    'Changwat': ['Changwat', 'C', 'Chw'],
    
    # 方向
    'North': ['North', 'N', 'Nth'],
    'South': ['South', 'S', 'Sth'],
    'East': ['East', 'E', 'Est'],
    'West': ['West', 'W', 'Wst'],
    'Northeast': ['Northeast', 'NE', 'N-E'],
    'Northwest': ['Northwest', 'NW', 'N-W'],
    'Southeast': ['Southeast', 'SE', 'S-E'],
    'Southwest': ['Southwest', 'SW', 'S-W'],
    'Central': ['Central', 'Ctrl', 'Ctr', 'C'],
    'Upper': ['Upper', 'Upr', 'Up'],
    'Lower': ['Lower', 'Lwr', 'Lo'],
    
    # 其他常见词
    'Number': ['Number', 'No', 'Num', 'Nr'],
    'Center': ['Center', 'Centre', 'Ctr', 'Cntr'],
    'Park': ['Park', 'Pk'],
    'Market': ['Market', 'Mkt', 'Mk'],
    'Village': ['Village', 'Vlg', 'Vil', 'Vill'],
    'Estate': ['Estate', 'Est', 'Ste'],
    'Heights': ['Heights', 'Hts', 'Ht'],
    'Mount': ['Mount', 'Mt', 'Mnt'],
    'Point': ['Point', 'Pt', 'Pnt'],
    'View': ['View', 'Vw'],
    'Junction': ['Junction', 'Jct', 'Jn', 'Junc'],
    'Crossing': ['Crossing', 'Xing', 'Crsg'],
    'Extension': ['Extension', 'Ext', 'Extn'],
    'Annex': ['Annex', 'Anx', 'An'],
}

# 可添加的地址前缀（大幅扩展）
ADDRESS_PREFIXES = [
    '',           # 无前缀（原始）
    'No ',        # No 804-19
    'No, ',       # No, 804-19
    'Nr ',        # Nr 804-19
    'Bldg ',      # Bldg 804-19
    'Unit ',      # Unit 804-19
    'Blk ',       # Blk 804-19
    'H ',         # H 804-19 (House)
    'Hse ',       # Hse 804-19
    'Fl ',        # Fl 804-19
    'Rm ',        # Rm 804-19
    'Apt ',       # Apt 804-19
    'Ste ',       # Ste 804-19
    'c-o ',       # c-o 804-19 (care of, since / not allowed)
    'Attn ',      # Attn 804-19
    'At ',        # At 804-19
    'Addr ',      # Addr 804-19
    '- ',         # - 804-19
    ', ',         # , 804-19
]

# 可添加的地址后缀（大幅扩展）- 注意：不含数字，避免改变地址中的数字
ADDRESS_SUFFIXES = [
    '',           # 无后缀（原始）
    ', Unit A',
    ', Unit B', 
    ', Unit C',
    ', Unit D',
    ', Unit E',
    ', Unit F',
    ', Fl A',
    ', Fl B',
    ', Fl G',     # Ground floor
    ', Floor G',
    ', Block A',
    ', Block B',
    ', Block C',
    ', Blk A',
    ', Blk B',
    ', Rm A',
    ', Rm B',
    ', Room A',
    ', Room B',
    ', Apt A',
    ', Apt B',
    ', Suite A',
    ', Suite B',
    ', Ste A',
    ', Ste B',
    ', Wing A',
    ', Wing B',
    ', Tower A',
    ', Tower B',
    ', Twr A',
    ', Section A',
    ', Section B',
    ', Sec A',
    ', Part A',
    ', Zone A',
    ', Area A',
    ' -',         # 尾部连字符
    ',',          # 尾部逗号
    ' - A',
    ' - B',
    ' _ A',
    ', A',
    ', B',
    ', C',
    ' A',
    ' B',
]

# 用于在单词中间插入的撇号位置候选
APOSTROPHE_INSERT_POSITIONS = [5, 6, 7, 8, 9, 10]  # 在长单词的这些位置可能插入撇号

# 可交换的词对（用于词序变体）
SWAPPABLE_WORD_PAIRS = [
    ('Road', 'Soi'),
    ('Street', 'Soi'),
    ('District', 'Road'),
    ('Subdistrict', 'Road'),
]

# 随机填充词（用于增加地址长度变体）
FILLER_WORDS = [
    'Near',
    'Behind',
    'Opp',       # Opposite
    'Beside',
    'Next to',
    'After',
    'Before',
    'Corner of',
    'Off',
]


def randomize_address_visible(address: str) -> str:
    """
    通过可见但不影响语义的方式生成地址变体
    
    利用 giffgaff 允许的字符: 字母、数字、' - _ , 和空格
    
    策略 (16种):
    1. 随机替换 - 和 _ 
    2. 随机添加/移动逗号
    3. 随机缩写/全写替换 (扩展版)
    4. 随机大小写变体
    5. 随机添加前缀 (No, Bldg, Unit, c-o 等)
    6. 随机添加后缀 (Unit A, Fl 1, Block A 等)
    7. 随机在长单词中插入撇号
    8. 空格变体 (单空格 ↔ 双空格处理)
    9. 连字符空格变体 (804-19 ↔ 804 - 19)
    10. 下划线作为单词分隔符
    11. 尾部标点变体
    12. 词序局部交换
    13. 添加填充词
    14. 数字分隔符变体 (保持数字不变)
    15. 撇号位置变体
    16. 混合大小写模式
    
    Args:
        address: 原始地址字符串
        
    Returns:
        str: 随机变体后的地址
    """
    if not address:
        return address
    
    result = address
    
    # 策略1: 随机替换 - 和 _ (35% 概率)
    if random.random() > 0.65:
        if '-' in result and '_' not in result:
            # 50% 概率全部替换，50% 只替换第一个
            if random.random() > 0.5:
                result = result.replace('-', '_')
            else:
                result = result.replace('-', '_', 1)
        elif '_' in result:
            result = result.replace('_', '-')
    
    # 策略2: 缩写/全写替换 (始终执行，增加变体)
    for full_form, variants in ADDRESS_ABBREVIATIONS.items():
        if len(variants) > 1:
            for variant in variants:
                if variant in result:
                    # 随机选择一个变体替换
                    new_variant = random.choice(variants)
                    if new_variant != variant:
                        result = result.replace(variant, new_variant, 1)
                    break
    
    # 策略3: 随机添加前缀 (25% 概率)
    if random.random() > 0.75:
        # 检查是否已有前缀
        has_prefix = any(result.startswith(p.strip()) for p in ADDRESS_PREFIXES if p)
        if not has_prefix:
            prefix = random.choice([p for p in ADDRESS_PREFIXES if p])
            result = prefix + result
    
    # 策略4: 随机添加后缀 (25% 概率)
    if random.random() > 0.75:
        # 检查是否已有后缀
        has_suffix = any(result.endswith(s.replace(', ', '').strip()) for s in ADDRESS_SUFFIXES if s)
        if not has_suffix:
            suffix = random.choice([s for s in ADDRESS_SUFFIXES if s])
            result = result + suffix
    
    # 策略5: 在长单词中随机插入撇号 (15% 概率)
    if random.random() > 0.85:
        words = result.split()
        for i, word in enumerate(words):
            # 只处理纯字母的长单词 (>10字符) 且不含撇号
            if len(word) > 10 and word.isalpha() and "'" not in word:
                valid_positions = [p for p in APOSTROPHE_INSERT_POSITIONS if p < len(word) - 1]
                if valid_positions:
                    pos = random.choice(valid_positions)
                    words[i] = word[:pos] + "'" + word[pos:]
                    break
        result = ' '.join(words)
    
    # 策略6: 随机在某处添加或移除逗号 (20% 概率)
    if random.random() > 0.80:
        words = result.split()
        if len(words) > 2:
            # 移除现有逗号
            words = [w.rstrip(',') for w in words]
            # 在随机位置添加逗号
            pos = random.randint(1, len(words) - 1)
            words[pos - 1] = words[pos - 1] + ','
            result = ' '.join(words)
    
    # 策略7: 大小写变体 (25% 概率)
    if random.random() > 0.75:
        case_choice = random.choice(['title', 'upper_first', 'lower', 'upper_words', 'mixed'])
        if case_choice == 'title':
            words = result.split()
            result = ' '.join(word.title() if word.isalpha() else word for word in words)
        elif case_choice == 'upper_first':
            if result:
                result = result[0].upper() + result[1:]
        elif case_choice == 'lower':
            # 只将非首字母小写
            if len(result) > 1:
                result = result[0] + result[1:].lower()
        elif case_choice == 'upper_words':
            # 随机将某些单词全大写
            words = result.split()
            for i in range(len(words)):
                if random.random() > 0.7 and words[i].isalpha():
                    words[i] = words[i].upper()
            result = ' '.join(words)
        elif case_choice == 'mixed':
            # 交替大小写模式 (仅对字母)
            words = result.split()
            for i in range(len(words)):
                if random.random() > 0.5 and words[i].isalpha():
                    words[i] = words[i].swapcase()
            result = ' '.join(words)
    
    # 策略8: 连字符空格变体 (20% 概率) - 804-19 ↔ 804 - 19
    if random.random() > 0.80:
        # 添加空格到连字符周围
        if re.search(r'\d-\d', result):
            if random.random() > 0.5:
                result = re.sub(r'(\d)-(\d)', r'\1 - \2', result)
            else:
                result = re.sub(r'(\d)-(\d)', r'\1-\2', result)  # 保持原样
        # 或者移除连字符周围的空格
        elif ' - ' in result:
            result = result.replace(' - ', '-')
    
    # 策略9: 下划线作为单词分隔符 (15% 概率)
    if random.random() > 0.85:
        words = result.split()
        if len(words) > 2:
            # 随机选择一个位置用下划线连接
            pos = random.randint(0, len(words) - 2)
            words[pos] = words[pos] + '_'
            # 移除下一个单词前的空格（通过直接拼接）
            result = ' '.join(words)
            result = result.replace('_ ', '_')
    
    # 策略10: 尾部标点变体 (15% 概率)
    if random.random() > 0.85:
        # 移除现有尾部标点
        result = result.rstrip(',-_ ')
        # 添加新的尾部标点
        tail_options = [',', '-', ' -', '']
        result = result + random.choice(tail_options)
    
    # 策略11: 添加填充词 (10% 概率) - 在地址开头或中间
    if random.random() > 0.90:
        filler = random.choice(FILLER_WORDS)
        words = result.split()
        if len(words) > 2:
            # 在随机位置插入填充词
            pos = random.randint(1, min(2, len(words) - 1))
            words.insert(pos, filler)
            result = ' '.join(words)
    
    # 策略12: 词序局部交换 (10% 概率)
    if random.random() > 0.90:
        words = result.split()
        if len(words) >= 4:
            # 只交换相邻的两个单词（不影响地址有效性太多）
            pos = random.randint(1, len(words) - 2)
            words[pos], words[pos + 1] = words[pos + 1], words[pos]
            result = ' '.join(words)
    
    # 策略13: 数字周围变体 (15% 概率) - 在数字后添加逗号或撇号
    if random.random() > 0.85:
        # 在数字后添加逗号（如 "804, Soi"）
        result = re.sub(r'(\d+)(\s+)([A-Za-z])', r'\1,\2\3', result, count=1)
    
    # 策略14: 撇号位置变体 (10% 概率) - 在单词开头或结尾加撇号
    if random.random() > 0.90:
        words = result.split()
        if words:
            # 选择一个非数字单词
            alpha_indices = [i for i, w in enumerate(words) if w.isalpha() and len(w) > 3]
            if alpha_indices:
                idx = random.choice(alpha_indices)
                # 在单词结尾添加撇号
                if random.random() > 0.5:
                    words[idx] = words[idx] + "'"
                else:
                    words[idx] = "'" + words[idx]
                result = ' '.join(words)
    
    # 策略15: 双逗号/双连字符模式 (5% 概率)
    if random.random() > 0.95:
        if ', ' in result:
            result = result.replace(', ', ',, ', 1)
        elif ' ' in result:
            # 在某处插入 " - - "
            words = result.split()
            if len(words) > 2:
                pos = random.randint(1, len(words) - 1)
                words.insert(pos, '-')
                result = ' '.join(words)
    
    # 策略16: 完全随机化某个单词的大小写 (10% 概率)
    if random.random() > 0.90:
        words = result.split()
        alpha_words = [(i, w) for i, w in enumerate(words) if w.isalpha()]
        if alpha_words:
            idx, word = random.choice(alpha_words)
            # 随机选择: 全大写、全小写、首字母大写
            case_type = random.choice(['upper', 'lower', 'capitalize'])
            if case_type == 'upper':
                words[idx] = word.upper()
            elif case_type == 'lower':
                words[idx] = word.lower()
            else:
                words[idx] = word.capitalize()
            result = ' '.join(words)
    
    # 最终清理
    result = re.sub(r',+', ',', result)      # 合并多个逗号
    result = re.sub(r'-+', '-', result)      # 合并多个连字符
    result = re.sub(r'_+', '_', result)      # 合并多个下划线
    result = re.sub(r'\s+', ' ', result)     # 合并多个空格
    result = re.sub(r"'+", "'", result)      # 合并多个撇号
    result = result.strip()
    
    # 确保结果仍然符合 giffgaff 的字符要求
    result = sanitize_address(result)
    result = re.sub(r',+', ',', result)      # 最终清理
    
    return result


def generate_address_variant(base_address: str, variant_id: Optional[int] = None) -> str:
    """
    生成地址变体，可选使用变体ID确保不同
    
    Args:
        base_address: 基础地址
        variant_id: 可选的变体ID，用于添加额外唯一性
        
    Returns:
        str: 变体地址
    """
    result = randomize_address_visible(base_address)
    
    # 如果提供了 variant_id，可以添加到地址中作为额外区分
    # 使用字母而不是数字，避免改变地址中原有的数字
    if variant_id is not None and random.random() > 0.5:
        # 将 variant_id 转换为字母组合 (A, B, ..., Z, AA, AB, ...)
        def id_to_letters(n):
            letters = []
            while n >= 0:
                letters.append(chr(65 + (n % 26)))  # A-Z
                n = n // 26 - 1
                if n < 0:
                    break
            return ''.join(reversed(letters))
        
        letter_suffix = id_to_letters(variant_id % 702)  # 702 = 26 + 26*26, gives A-ZZ
        suffixes = [
            f"Unit {letter_suffix}",
            f"Apt {letter_suffix}",
            f"Room {letter_suffix}",
            f"Blk {letter_suffix}",
            f"Sec {letter_suffix}",
        ]
        # 只有 30% 概率添加后缀
        if random.random() > 0.7:
            result = f"{result}, {random.choice(suffixes)}"
    
    return result


# ============= 便捷函数 =============

def get_random_user(email_domains=None):
    """
    快速获取随机用户信息
    
    Args:
        email_domains: 可选的邮箱域名列表
        
    Returns:
        dict: 包含 first_name, last_name, email 的字典
    """
    generator = NameGenerator(email_domains=email_domains)
    return generator.generate_user_info()


# ============= 测试代码 =============

if __name__ == "__main__":
    print("[Test] Random Name and Email Generator")
    print("=" * 50)
    
    # 使用默认域名
    generator = NameGenerator()
    
    print("\n[Generate] 10 random users:\n")
    for i in range(10):
        user = generator.generate_user_info()
        print(f"  {i+1}. {user['first_name']:12} {user['last_name']:12} -> {user['email']}")
    
    # 使用自定义域名
    print("\n[Generate] Custom domain (example.com):\n")
    custom_generator = NameGenerator(email_domains=['example.com'])
    
    for i in range(5):
        user = custom_generator.generate_user_info()
        print(f"  {i+1}. {user['first_name']:12} {user['last_name']:12} -> {user['email']}")
    
    print("\n[Done] Test completed")
