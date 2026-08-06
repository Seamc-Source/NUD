











































from __future__ import annotations

import re
import os
import sys
import time
import importlib
import importlib.util


NUD_VERSION = '0.9'


CHANGELOG = [
    '0.9      2026/8/5      新增按钮/物品文字可选（/bot/名字/txt//x=0/y=0 无文字纯色块）；自定义库（自己用 Python 写库放 lib/ 目录，import 库名 即可用）；修复 17 个 Bug（注释引号感知剥离、for/wait 上限、重复按钮名/else 校验、== 提示、数字开头算术、列表引号内逗号、or/and 不误切、函数参数恢复、色号范围、math 除零/取余零/负数指数）；控制流升级（函数体内支持 if/else/for；if 条件支持字面量比较如 if 1=1:）；键盘小游戏示例；wait 支持小数秒；/m/ 坐标支持变量；命名规则公告（变量/按钮/函数名只能用字母开头，字母数字下划线，不能用中文）',
    '0.8      2026/8/5      新增询问 input("提示")；键盘检测 import nud-key（open key / a=<key> / die key）；列表 a=[1,2]（print(str a) 输出 1,2 / print(int 0 a) 取第 1 个元素）；行内注释 ←（如 print(str a) ← 输出: 1,2）；实时输出（边运行边显示）；猜数字经典版；音乐 /m/"歌.mp3"/m/（音量 /m/v=N/m/、倍速 /m/s=N/m/、暂停 /m/die/m/，只支持 MP3）',
    '0.7      2026/8/3      新增随机数 import bm；触碰事件 /e/名字/e/#语句；坐标移动 import xym；拼接 字and变量；比较运算 import nud-if（> < >= <= or and）',
    '0.6      2026/8/3      新增弹窗语法 import pop + {pop}...{pop}；官网在线编程；积分制仅在线版',
    '0.5      2026/8/3      新增显示语法 /L/名字/L/；for 只认 for(次数):；函数内可改全局变量；IDE 项目面板；按钮高亮 import botlight',
    '0.4      2026/8/2      新增物品语法 /p/；代码补全与语法高亮；.und 可打包 exe',
    '0.3      2026/8/2      更新日志功能；按钮贴图全格式（Pillow）；函数支持换行缩进',
    '0.2      2026/8/2      自定义函数 /def/；注释改 ^注释^；wait(n) 动画时长',
    '0.1      2026/8/1      首个版本：print / 变量 / if / for / 按钮 / 移动语法',
]




ERR_GENESIS = ('Genesis not found.', '找不到创世纪（起源）。')
ERR_IDENTITY = ('Identity corrupted.', '身份已损坏（名字不纯粹）。')
ERR_DOPPELGANGER = ('Doppelganger detected.', '检测到二重身（重名了）。')
ERR_SYNTAX = ('Syntax noise detected.', '检测到语法噪音（多余的符号）。')
ERR_TYPE = ('Type mismatch.', '类型不匹配（不能直接打印数字）。')
ERR_LOOP = ('Loop overflow.', '循环溢出（别转了，晕了）。')
ERR_BRACKET = ('Bracket incomplete.', '括号不完整（有头无尾）。')
ERR_TARGET = ('Target void.', '目标为空（藏了个寂寞）。')
ERR_ENTITY = ('Entity missing.', '实体缺失（找不到这东西）。')
ERR_CASE = ('Case sensitive.', '大小写敏感（NUD 很挑剔）。')
ERR_GHOST = ('Ghost not found.', '找不到幽灵（想显示个不存在的）。')
ERR_LIB = ('Library missing.', '库缺失（没导入模块）。')
ERR_INDENT = ('Indentation lost.', '缩进丢失（层级乱了）。')
ERR_DEPRECATED = ('Deprecated syntax.', '语法已弃用（老古董了）。')
ERR_ARG = ('Argument error.', '参数错误（给多了或给少了）。')
ERR_SIGNAL = ('Signal unknown.', '未知信号（这是啥？）。')






_LIBS: dict = {}

_imported_libs: set = set()


def register_lib(name: str, parser=None, executor=None, module=None):

    _LIBS[name.lower()] = {
        'parser': parser,
        'executor': executor,
        'module': module,
    }


def load_lib(name: str) -> bool:

    name = name.lower()
    if name in _LIBS:
        return True
    try:

        core_dirs = []
        try:
            core_dirs.append(os.path.dirname(os.path.abspath(__file__)))
        except (NameError, TypeError):
            pass
        try:
            core_dirs.append(os.path.dirname(os.path.abspath(sys.executable)))
        except Exception:
            pass
        core_dirs.append(os.getcwd())
        for core_dir in dict.fromkeys(core_dirs):
            lib_dir = os.path.join(core_dir, 'lib')
            if not os.path.isdir(lib_dir):
                continue
            lib_path = os.path.join(lib_dir, f'{name}.py')
            if not os.path.exists(lib_path):
                continue
            spec = importlib.util.spec_from_file_location(f'nud_lib_{name}', lib_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            register_lib(
                name,
                parser=getattr(module, 'parse_line', None),
                executor=getattr(module, 'execute', None),
                module=module,
            )
            return True
        return False
    except Exception:
        return False


def get_lib(name: str):

    return _LIBS.get(name.lower())


def _try_lib_parse(content: str, ln: int, sm_imported: bool, imported_libs: dict = None):







    if imported_libs is None:
        imported_libs = {name: get_lib(name) for name in _imported_libs}
    first_err = None
    for lib_name, lib_info in imported_libs.items():
        if not lib_info:
            continue
        parser = lib_info.get('parser')
        if not callable(parser):
            continue
        try:
            res, err = parser(content, ln, sm_imported)
        except Exception:
            continue
        if isinstance(res, dict):
            node = Node(res.pop('type', 'LIB_NODE'), res.pop('line', ln), lib=lib_name, **res)
            return node, None
        if err and first_err is None:
            first_err = err
    return None, first_err





class Color:


    MAP = {
        30: '\033[30m', 31: '\033[31m', 32: '\033[32m',
        33: '\033[33m', 34: '\033[34m', 35: '\033[35m',
        36: '\033[36m', 37: '\033[37m',
    }
    END = '\033[0m'

    @staticmethod
    def apply(text: str, code: int) -> str:

        c = Color.MAP.get(code)
        return f'{c}{text}{Color.END}' if c else text





ENTRY = 'ENTRY'
ASSIGN = 'ASSIGN'
PRINT = 'PRINT'
PRINT_C = 'PRINT_C'
IF = 'IF'
ELSE = 'ELSE'
FOR_N = 'FOR_N'
FOR_C = 'FOR_C'
BLOCK = 'BLOCK'
CONCAT = 'CONCAT'
BUTTON = 'BUTTON'
ITEM = 'ITEM'
HIDE = 'HIDE'
SHOW = 'SHOW'
MOVE = 'MOVE'
MUSIC = 'MUSIC'
IMPORT_SM = 'IMPORT_SM'
IMPORT_LIB = 'IMPORT_LIB'
WAIT = 'WAIT'
FUNC_DEF = 'FUNC_DEF'
FUNC_CALL = 'FUNC_CALL'
BOTLIGHT = 'BOTLIGHT'
IMPORT_BOTLIGHT = 'IMPORT_BOTLIGHT'
IMPORT_POP = 'IMPORT_POP'
POPUP = 'POPUP'
DIE_POP = 'DIE_POP'
IMPORT_BM = 'IMPORT_BM'
BM_RAND = 'BM_RAND'
TOUCH = 'TOUCH'
IMPORT_XYM = 'IMPORT_XYM'
XY_MOVE = 'XY_MOVE'
IMPORT_NUDIF = 'IMPORT_NUDIF'
INPUT = 'INPUT'
IMPORT_NUDKEY = 'IMPORT_NUDKEY'
OPEN_KEY = 'OPEN_KEY'
KEY_READ = 'KEY_READ'
DIE_KEY = 'DIE_KEY'
MULTI = 'MULTI'


class Node:


    def __init__(self, type: str, line: int = -1, **kw):
        self.type = type
        self.line = line
        self.__dict__.update(kw)
        self.body = kw.get('body', [])
        self.else_body = kw.get('else_body', [])

    def __repr__(self) -> str:
        return f'<Node {self.type}>'








_BTN_RE = re.compile(
    r'^按钮\s+([A-Za-z_][A-Za-z0-9_]*)\s+\"([^\"]*)\"\s+x\s*=\s*(-?\d+)\s+y\s*=\s*(-?\d+)'
    r'(?:\s+c\s*=\s*(-?\d+))?'
    r'(?:\s+图\s*=\s*\"([^\"]*)\")?\s*:?\s*$'
)



_NAME = r'[A-Za-z_][A-Za-z0-9_]*'


_RESERVED_NAMES = {'print', 'if', 'else', 'for', 'def', 'import', 'wait', 'input',
                   'open', 'key', 'die', 'return', 'break', 'x', 'y', 'xy'}


def _name_reserved(name: str):

    low = name.lower()
    if low in _RESERVED_NAMES:
        if low in ('x', 'y', 'xy'):
            return f"'{name}' 是坐标保留字：只能读按钮坐标（如 x(球)），不能当变量名"
        return f"'{name}' 是 NUD 关键词，不能当变量名"
    return None
_BOT_HEAD_RE = re.compile(r'^/bot/(' + _NAME + r')/txt/(.*)$')

_P_HEAD_RE = re.compile(r'^/p/([A-Za-z_][A-Za-z0-9_]*)/txt/(.*)$')


_BOT_ATTR_RE = re.compile(r'^(c|x|y|img|图)\s*=\s*(.*)$', re.IGNORECASE)


_BOT_BAD_ATTR_RE = re.compile(r'^([^\s=]+)\s*=')


_HIDE_RE = re.compile(r'^/h/([A-Za-z_][A-Za-z0-9_]*)/h/$')


_SHOW_RE = re.compile(r'^/L/([A-Za-z_][A-Za-z0-9_]*)/L/$')

_SHOW_CASE_RE = re.compile(r'^/[lL]/([A-Za-z_][A-Za-z0-9_]*)/[lL]/$')



_COORD = r'(-?\d+|[A-Za-z_][A-Za-z0-9_]*)'

_MOVE_RE = re.compile(
    r'^/m/([A-Za-z_][A-Za-z0-9_]*)/x\s*=\s*' + _COORD + r'\s*/\s*y\s*=\s*' + _COORD + r'\s*$'
)


_MUSIC_PLAY_RE = re.compile(r'^/m/"(.*?)"/m/$')
_MUSIC_VOL_RE = re.compile(r'^/m/v\s*=\s*(\d+)/m/$')
_MUSIC_SPEED_RE = re.compile(r'^/m/s\s*=\s*(\d+(?:\.\d+)?)/m/$')
_MUSIC_DIE_RE = re.compile(r'^/m/die/m/$')


_SM_MOVE_RE = re.compile(
    r'^sm:/m/([A-Za-z_][A-Za-z0-9_]*)/x\s*=\s*' + _COORD + r'\s*/\s*y\s*=\s*' + _COORD + r'\s*$'
)



_IMPORT_RE = re.compile(r'^import\s+([A-Za-z_][A-Za-z0-9_-]*)\s*$', re.IGNORECASE)


_WAIT_RE = re.compile(r'^wait\s*\(\s*(\d+(?:\.\d+)?)\s*\)\s*$', re.IGNORECASE)




_DEF_RE = re.compile(r'^/def/\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*:?\s*(.*)$')

_DEF_PARAM_RE = re.compile(r'^/v/([A-Za-z_][A-Za-z0-9_]*)')

_CALL_RE = re.compile(r'^def\s+([A-Za-z_][A-Za-z0-9_]*)\s*(.*)$')

_CALL_ARG_RE = re.compile(r'^/([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^/]+)')


_SM_MOVE2_RE = re.compile(
    r'^/sm/([A-Za-z_][A-Za-z0-9_]*)/x\s*=\s*' + _COORD + r'\s*/\s*y\s*=\s*' + _COORD + r'\s*$'
)


_XYM_RE = re.compile(
    r'^/xym/([A-Za-z_][A-Za-z0-9_]*)/(x|y)\s*([+-])\s*(\d+)\s*$'
)


X_MIN, X_MAX = -240, 240
Y_MIN, Y_MAX = -180, 180


BUTTON_DEFAULTS = {
    'name': '',
    'text': '',
    'text_kind': 'lit',
    'x': 0,
    'y': 0,
    'color': 32,
    'image': None,
    'hidden': False,
    'clickable': True,
}


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


def _parse_coord(raw, env=None):

    if isinstance(raw, (int, float)):
        return int(raw)
    s = str(raw).strip()
    try:
        return int(float(s))
    except ValueError:
        pass
    if env is not None and s in env:
        try:
            return int(float(env[s]))
        except (TypeError, ValueError):
            return 0
    return 0


def _coord_node(raw):

    s = str(raw).strip()
    try:
        return int(float(s))
    except ValueError:
        return s








def _xym_parse_line(content: str, line_num: int, sm_imported: bool):

    m = _XYM_RE.match(content.strip())
    if m:
        delta = int(m.group(4)) if m.group(3) == '+' else -int(m.group(4))
        return {'type': XY_MOVE, 'line': line_num,
                'name': m.group(1), 'axis': m.group(2), 'delta': delta}, None
    if content.strip().startswith('/xym/'):
        return None, '坐标移动写法: /xym/名字/x+100 或 /xym/名字/y-50（x/y 后跟 +/-数字）'
    return None, None


def _xym_execute(node, env, registry, moves, output=None):

    name = getattr(node, 'name', '')
    axis = getattr(node, 'axis', 'x')
    delta = getattr(node, 'delta', 0)
    for b in registry:
        if b.get('name') == name:
            if axis == 'x':
                nv = b.get('x', 0) + delta
                b['x'] = _clamp(int(nv), X_MIN, X_MAX)
            else:

                nv = b.get('y', 0) - delta
                b['y'] = _clamp(int(nv), Y_MIN, Y_MAX)
            moves.append({'name': name, 'x': b['x'], 'y': b['y'], 'smooth': False})
            return None
    return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到名为 '{name}' 的按钮/物品，无法移动"


register_lib('xym', parser=_xym_parse_line, executor=_xym_execute)


def _unquote(s: str):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ('"', "'"):
        s = s[1:-1]
    return s or None


def _split_bot_segments(s: str) -> list:
    parts: list = []
    buf: list = []
    quote = None
    for ch in s:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
        elif ch in ('"', "'"):
            quote = ch
            buf.append(ch)
        elif ch == '/':
            parts.append(''.join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append(''.join(buf))
    return parts


def _parse_bot_line(content: str):

    m = _BOT_HEAD_RE.match(content.strip())
    is_item = False
    if not m:
        m = _P_HEAD_RE.match(content.strip())
        is_item = True
    if not m:

        m_bad = re.match(r'^/(bot|p)/([a-zA-Z0-9_]+)/', content.strip())
        if m_bad:
            name_part = m_bad.group(2)
            if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', name_part):
                kind = '按钮' if m_bad.group(1) == 'bot' else '物品'
                return None, f"{ERR_IDENTITY[0]} {ERR_IDENTITY[1]} {kind}名 '{name_part}' 不合法" \
                             f'（名字须字母开头，只用字母和数字，禁用下划线）'

            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content.strip()}（正确写法: /bot/名字/txt/内容/c=色号/x=坐标/y=坐标）'
        return None, None

    attrs = dict(BUTTON_DEFAULTS)
    attrs['name'] = m.group(1)
    attrs['clickable'] = not is_item

    segs = _split_bot_segments(m.group(2))
    text_parts: list = []
    seen_attr = False

    for i, seg in enumerate(segs):
        st = seg.strip()
        am = _BOT_ATTR_RE.match(st) if i > 0 else None
        if am:
            seen_attr = True
            key = am.group(1).lower()
            val = am.group(2).strip()
            if key == 'c':
                if not re.match(r'^\d+$', val):
                    return None, f'按钮色号必须是整数: c={val}'
                attrs['color'] = int(val)
            elif key == 'x':
                if not re.match(r'^-?\d+$', val):
                    return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 按钮坐标必须是整数: x={val}'
                attrs['x'] = _clamp(int(val), X_MIN, X_MAX)
            elif key == 'y':
                if not re.match(r'^-?\d+$', val):
                    return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 按钮坐标必须是整数: y={val}'
                attrs['y'] = _clamp(int(val), Y_MIN, Y_MAX)
            else:
                attrs['image'] = _unquote(val)
        elif i > 0 and _BOT_BAD_ATTR_RE.match(st):
            bad = _BOT_BAD_ATTR_RE.match(st).group(1)
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 无法识别的按钮属性: {bad}=（可用 c= / x= / y= / img=）'
        elif seen_attr:
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 无法识别的按钮属性: {st}（可用 c= / x= / y= / img=）'
        else:
            text_parts.append(seg)

    text_expr = '/'.join(text_parts).strip()
    if not text_expr:

        attrs['text'] = ''
        attrs['text_kind'] = 'lit'
        return attrs, None

    if (text_expr.startswith('"') and text_expr.endswith('"')) or \
       (text_expr.startswith("'") and text_expr.endswith("'")):
        attrs['text'], attrs['text_kind'] = text_expr[1:-1], 'lit'
    elif re.match(r'^str\s+[A-Za-z_][A-Za-z0-9_]*$', text_expr):
        attrs['text'], attrs['text_kind'] = text_expr.split()[1], 'var'
    elif re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', text_expr):
        attrs['text'], attrs['text_kind'] = text_expr, 'var'
    else:
        return None, f'{ERR_TYPE[0]} {ERR_TYPE[1]} 按钮文字无法识别: {text_expr}（应为 "文字" / str 变量 / 变量）'

    return attrs, None


def _parse_concat_parts(expr: str):

    if 'and' not in expr:
        return None
    parts = []
    for seg in expr.split('and'):
        seg = seg.strip()
        if not seg:
            return None
        if (seg.startswith('"') and seg.endswith('"')) or (seg.startswith("'") and seg.endswith("'")):
            parts.append({'lit': seg[1:-1]})
        elif re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', seg):
            parts.append({'ref': seg})
        else:
            return None
    return parts


def _strip_inline_comments(line: str) -> str:







    out = []
    i = 0
    n = len(line)
    quote = None
    while i < n:
        ch = line[i]
        if quote is not None:
            out.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue

        if ch in ('"', "'"):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == '←':
            break
        if ch == '^':
            j = line.find('^', i + 1)
            if j != -1:
                i = j + 1
                continue
            out.append(ch)
            i += 1
            continue
        out.append(ch)
        i += 1
    return ''.join(out).rstrip()


def _parse_inline_stmt(content: str, ln: int, sm_imported: bool):

    c = content.strip()
    if not c:
        return None, None

    c = _strip_inline_comments(c)
    if not c:
        return None, None



    if '#' in c and not c.startswith('/def/') and not c.startswith('def '):
        segs = c.split('#')
        subs = []
        ok = True
        for seg in segs:
            seg = seg.strip()
            if not seg:
                continue
            node, err = _parse_inline_stmt(seg, ln, sm_imported)
            if err or node is None:
                ok = False
                break
            subs.append(node)
        if ok and subs:
            if len(subs) == 1:
                return subs[0], None
            return Node(MULTI, ln, body=subs), None



    m = re.match(r'^print\s*\(\s*(.+?)\s*\)(?:\s*c\s*=\s*(\d+))?\s*$', c)
    if m and 'and' in m.group(1):
        parts = _parse_concat_parts(m.group(1))
        if parts:
            if m.group(2):
                return Node(PRINT_C, ln, concat=parts, color=int(m.group(2))), None
            return Node(PRINT, ln, concat=parts), None


    m = re.match(r'^print\s*\(\s*"([^"]*)"\s*\)\s*c\s*=\s*(\d+)\s*$', c)
    if m:
        return Node(PRINT_C, ln, text=m.group(1), color=int(m.group(2))), None

    m = re.match(r'^print\s*\(\s*"([^"]*)"\s*\)\s*$', c)
    if m:
        return Node(PRINT, ln, text=m.group(1)), None

    m = re.match(r'^print\s*\(\s*str\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*c\s*=\s*(\d+)\s*$', c)
    if m:
        return Node(PRINT_C, ln, ref=m.group(1), str_mode=True, color=int(m.group(2))), None

    m = re.match(r'^print\s*\(\s*str\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', c)
    if m:
        return Node(PRINT, ln, ref=m.group(1), str_mode=True), None

    m = re.match(r'^print\s*\(\s*int\s+(\d+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', c)
    if m:
        return Node(PRINT, ln, ref=m.group(2), list_index=int(m.group(1))), None

    m = re.match(r'^print\s*\(\s*int\s+(\d+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*c\s*=\s*(\d+)\s*$', c)
    if m:
        return Node(PRINT_C, ln, ref=m.group(2), list_index=int(m.group(1)), color=int(m.group(3))), None

    m = re.match(r'^print\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', c)
    if m:
        return Node(PRINT, ln, ref=m.group(1), str_mode=False), None

    m = _WAIT_RE.match(c)
    if m:
        return Node(WAIT, ln, seconds=float(m.group(1))), None

    m = re.match(r'^for\s*\(\s*(\d+|[A-Za-z_][A-Za-z0-9_]*)\s*\)\s*:?\s*$', c)
    if m:
        g = m.group(1)
        return Node(FOR_N, ln,
                    count=int(g) if g.isdigit() else None,
                    count_ref=g if not g.isdigit() else None), None

    m = re.match(r'^for\s+(.+):\s*$', c)
    if m:
        if re.match(r'^\d+$', m.group(1).strip()):
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（计次循环要写括号，正确写法: for({m.group(1).strip()}):）'
        return Node(FOR_C, ln, condition=m.group(1)), None

    m = re.match(r'^if\s+(.+):\s*$', c)
    if m:
        return Node(IF, ln, condition=m.group(1)), None

    if c == 'else' or c == 'else:':
        return Node(ELSE, ln), None

    if c.startswith('if ') or c.startswith('if('):
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（正确写法: if 条件:）'

    if c.startswith('for ') or c.startswith('for('):
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（计次循环要写括号: for(次数):，条件循环: for 条件:）'

    if c.startswith('sm:/m/'):
        m = _SM_MOVE_RE.match(c)
        if m:
            if not sm_imported:
                return None, f'{ERR_LIB[0]} {ERR_LIB[1]} sm 滑动语法需要先 import sm'
            return Node(MOVE, ln, name=m.group(1),
                        x=_coord_node(m.group(2)),
                        y=_coord_node(m.group(3)),
                        smooth=True), None
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（正确写法: sm:/m/名字/x=N/y=M）'

    if c.startswith('/sm/'):
        m = _SM_MOVE2_RE.match(c)
        if m:
            if not sm_imported:
                return None, f'{ERR_LIB[0]} {ERR_LIB[1]} /sm/ 滑动语法需要先 import slowmove'
            return Node(MOVE, ln, name=m.group(1),
                        x=_coord_node(m.group(2)),
                        y=_coord_node(m.group(3)),
                        smooth=True), None
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（正确写法: /sm/名字/x=N/y=M）'

    if c.startswith('/m/'):
        m = _MUSIC_PLAY_RE.match(c)
        if m:
            return Node(MUSIC, ln, action='play', file=m.group(1)), None
        m = _MUSIC_VOL_RE.match(c)
        if m:
            return Node(MUSIC, ln, action='volume', value=int(m.group(1))), None
        m = _MUSIC_SPEED_RE.match(c)
        if m:
            return Node(MUSIC, ln, action='speed', value=float(m.group(1))), None
        m = _MUSIC_DIE_RE.match(c)
        if m:
            return Node(MUSIC, ln, action='die'), None
        m = _MOVE_RE.match(c)
        if m:
            return Node(MOVE, ln, name=m.group(1),
                        x=_coord_node(m.group(2)),
                        y=_coord_node(m.group(3)),
                        smooth=False), None
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（正确写法: /m/名字/x=N/y=M 或音乐 /m/"歌.mp3"/m/）'

    if c.startswith('/h/'):
        m = _HIDE_RE.match(c)
        if m:
            return Node(HIDE, ln, target=m.group(1)), None

    if c.startswith('/L/') or c.startswith('/l/'):
        m = _SHOW_RE.match(c)
        if m:
            return Node(SHOW, ln, target=m.group(1)), None
        if _SHOW_CASE_RE.match(c):
            return None, f'{ERR_CASE[0]} {ERR_CASE[1]} {c}（正确写法: /L/名字/L/，L 必须大写）'
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {c}（正确写法: /L/名字/L/，L 必须大写）'

    m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*input\s*\(\s*"([^"]*)"\s*\)\s*$', c)
    if m:
        return Node(INPUT, ln, name=m.group(1), prompt=m.group(2)), None

    if c == 'open key':
        return Node(OPEN_KEY, ln), None
    if c == 'die key':
        return Node(DIE_KEY, ln), None
    m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*<key>\s*$', c)
    if m:
        return Node(KEY_READ, ln, name=m.group(1)), None

    m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$', c)
    if m:
        rsv = _name_reserved(m.group(1))
        if rsv:
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {rsv}'
        return Node(ASSIGN, ln, name=m.group(1), value=m.group(2).strip()), None

    if c.startswith('def '):
        m = _CALL_RE.match(c)
        if not m:
            return None, f'{ERR_ARG[0]} {ERR_ARG[1]} def 调用写错了（正确写法: def 名字 [/参数=值]）'
        args = {}
        rest = (m.group(2) or '').strip()
        while rest:
            am = _CALL_ARG_RE.match(rest)
            if not am:
                return None, f'{ERR_ARG[0]} {ERR_ARG[1]} def 调用参数写错了（正确写法: def 名字 /参数=值/参数=值）'
            args[am.group(1)] = am.group(2).strip()
            rest = rest[len(am.group(0)):].strip()
        return Node(FUNC_CALL, ln, name=m.group(1), args=args), None


    lib_node, lib_err = _try_lib_parse(c, ln, sm_imported)
    if lib_node is not None:
        return lib_node, None
    if lib_err:
        return None, lib_err


    if re.match(r'^[一-龥]', c):
        return None, f'名字不能是中文（公告规则：变量名/按钮名只能用字母开头，字母、数字、下划线组成）: {c}'

    return None, f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} 函数体语句无法识别: {c}'









_TAGS = ('ti', 'txt', 'txt2', 'bot', 'cil', 'h', 'L', 'b')

def _pop_next_tag(body: str, pos: int):

    m = re.search(r'<(ti|txt|txt2|bot|cil|h|L|b)\b[^>]*>', body[pos:])
    if not m:
        return None
    tag = m.group(1)
    start = pos + m.end()

    close_re = re.compile(r'</' + re.escape(tag) + r'>|<' + re.escape(tag) + r'\b[^>]*>')
    cm = close_re.search(body, start)
    if not cm:
        return tag, start, len(body), len(body)
    return tag, start, cm.start(), cm.end()

def _parse_popup(content: str, ln: int):

    inner = content.strip()
    if not (inner.startswith('{pop}') and inner.endswith('{pop}')):
        return None, None
    body = inner[5:-5].strip()

    if not body:
        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗块不能为空（正确写法: {{pop}}<ti>标题<ti><txt>内容<txt>{{pop}}）'

    spec = {'title': '', 'lines': [], 'buttons': [], 'height': None, 'width': None,
            'max': 9, 'toggle': None}

    m = re.search(r'/h\s*=\s*(-?\d+)\s*/a\s*=\s*(-?\d+)', body)
    if m:
        h_v, a_v = int(m.group(1)), int(m.group(2))
        if h_v <= 0 or a_v <= 0:
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗尺寸必须是正数（/h=高/a=宽，例: /h=300/a=240，你写的是 /h={h_v}/a={a_v}）'
        spec['height'] = h_v
        spec['width'] = a_v
        body = body[:m.start()] + body[m.end():]
    elif re.search(r'/h\s*=\s*-?\d+', body) or re.search(r'/a\s*=\s*-?\d+', body):

        return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗尺寸要成对写（/h=高/a=宽，例: /h=300/a=240）'

    m = re.search(r'最大\s*(\d+)', body)
    if m:
        if int(m.group(1)) <= 0:
            return None, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗最大元素数必须 ≥1（你写的是 最大{m.group(1)}）'
        spec['max'] = int(m.group(1))
        body = body[:m.start()] + body[m.end():]


    m_tog = re.search(r'<h>(.*?)<L>(.*?)<b>', body)
    if m_tog:
        def _strip_txt(x):

            x = re.sub(r'^<txt>', '', x.strip())
            x = re.sub(r'<txt>$', '', x)
            return x.strip()
        spec['toggle'] = {'hide': _strip_txt(m_tog.group(1)), 'show': _strip_txt(m_tog.group(2))}
        body = body[:m_tog.start()] + body[m_tog.end():]


    pos = 0
    last_bot = None
    while pos < len(body):
        found = _pop_next_tag(body, pos)
        if not found:
            break
        tag, s, e, after = found
        val = body[s:e].strip()
        pos = after
        if tag == 'ti':
            spec['title'] = val
        elif tag in ('txt', 'txt2'):
            spec['lines'].append({'text': val, 'kind': tag})
        elif tag == 'bot':
            b = {'text': val, 'click': None}
            spec['buttons'].append(b)
            last_bot = b
        elif tag == 'cil':

            inner_txt = re.search(r'<txt>([^<]*)<txt>', val)
            click_text = inner_txt.group(1).strip() if inner_txt else val.strip()
            if last_bot is not None:
                last_bot['click'] = click_text
            else:
                spec.setdefault('click_default', click_text)
    return Node(POPUP, ln, spec=spec), None


def parse(source: str):

    lines = source.split('\n')








    merged = []
    pre_errors = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if s == '{pop}':
            block_lines = []
            j = i + 1
            closed = False
            while j < len(lines):
                sj = lines[j].strip()
                if sj == '{pop}':
                    closed = True
                    break
                block_lines.append(lines[j])
                j += 1
            if not closed:

                pre_errors.append((i + 1, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗块缺少结尾 {{pop}}（{{pop}} 和 {{pop}} 要成对出现）'))
                merged.append('')
            else:
                inner = '\n'.join(block_lines).strip()
                merged.append('{pop}' + inner + '{pop}')
                i = j
        else:
            merged.append(raw)
        i += 1
    lines = merged


    first = lines[0].strip() if lines else ''
    if first != '/being/':
        return None, [(1, f'{ERR_GENESIS[0]} {ERR_GENESIS[1]} 第 1 行必须写 /being/ 作为程序入口')]


    flat = []
    errors: list = []
    reported: set = set()
    sm_imported = False
    botlight_imported = False
    pop_imported = False
    bm_imported = False
    nudif_imported = False
    nudkey_imported = False
    imported_libs = {}

    skip_lines: set = set()

    for i in range(1, len(lines)):
        raw = lines[i]
        ln = i + 1
        if i in skip_lines:
            continue
        content = _strip_inline_comments(raw)
        content = content.strip()
        if content == '' or content.startswith('#'):
            continue
        indent = len(raw) - len(raw.lstrip())




        if '#' in content and not content.startswith('#'):
            segs = content.split('#')
            parsed = []
            ok = True
            for seg in segs:
                seg = seg.strip()
                if not seg:
                    continue
                node, err = _parse_inline_stmt(seg, ln, sm_imported)
                if err or node is None:
                    ok = False
                    break
                parsed.append(node)
            if ok and parsed:
                if len(parsed) == 1:
                    flat.append((indent, parsed[0], ln))
                else:
                    flat.append((indent, Node(MULTI, ln, body=parsed), ln))
                continue


        indent = len(raw) - len(raw.lstrip())
        node = None


        if content.startswith('//'):
            errors.append((ln, f'{ERR_DEPRECATED[0]} {ERR_DEPRECATED[1]} {content.strip()}（请写成 ^注释内容^）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        m = re.match(r'^print\s*\(\s*"([^"]*)"\s*\)\s*c\s*=\s*(\d+)\s*$', content)
        if m:
            node = Node(PRINT_C, ln, text=m.group(1), color=int(m.group(2)))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*"([^"]*)"\s*\)\s*$', content)
        if m:
            node = Node(PRINT, ln, text=m.group(1))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*str\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*c\s*=\s*(\d+)\s*$', content)
        if m:
            node = Node(PRINT_C, ln, ref=m.group(1), str_mode=True, color=int(m.group(2)))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*str\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', content)
        if m:
            node = Node(PRINT, ln, ref=m.group(1), str_mode=True)
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*int\s+(\d+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', content)
        if m:
            node = Node(PRINT, ln, ref=m.group(2), list_index=int(m.group(1)))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*int\s+(\d+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*c\s*=\s*(\d+)\s*$', content)
        if m:
            node = Node(PRINT_C, ln, ref=m.group(2), list_index=int(m.group(1)), color=int(m.group(3)))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', content)
        if m:
            node = Node(PRINT, ln, ref=m.group(1), str_mode=False)
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^print\s*\(\s*(.+?)\s*\)(?:\s*c\s*=\s*(\d+))?\s*$', content)
        if m and 'and' in m.group(1):
            parts = _parse_concat_parts(m.group(1))
            if parts:
                if m.group(2):
                    node = Node(PRINT_C, ln, concat=parts, color=int(m.group(2)))
                else:
                    node = Node(PRINT, ln, concat=parts)
                flat.append((indent, node, ln))
                continue


        if content.startswith('print('):
            rest = content[len('print('):].strip()
            if '/m/' in rest or 'sm:' in rest or '按钮' in rest:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content.strip()}（NUD 一行只能写一条语句，请把 print 和后面的语句分行写）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue


        m = _BTN_RE.match(content)
        if m:
            x = _clamp(int(m.group(3)), X_MIN, X_MAX)
            y = _clamp(int(m.group(4)), Y_MIN, Y_MAX)
            color = int(m.group(5)) if m.group(5) else BUTTON_DEFAULTS['color']
            node = Node(
                BUTTON, ln,
                name=m.group(1),
                text=m.group(2),
                text_kind='lit',
                x=x, y=y,
                color=color,
                image=m.group(6) or None,
            )
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^for\s*\(\s*(\d+|[A-Za-z_][A-Za-z0-9_]*)\s*\)\s*:?\s*$', content)
        if m:
            g = m.group(1)
            node = Node(FOR_N, ln,
                        count=int(g) if g.isdigit() else None,
                        count_ref=g if not g.isdigit() else None)
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^for\s+(.+):\s*$', content)
        if m:

            if re.match(r'^\d+$', m.group(1).strip()):
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（计次循环要写括号，正确写法: for({m.group(1).strip()}):）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            node = Node(FOR_C, ln, condition=m.group(1))
            flat.append((indent, node, ln))
            continue


        m = re.match(r'^if\s+(.+):\s*$', content)
        if m:
            node = Node(IF, ln, condition=m.group(1))
            flat.append((indent, node, ln))
            continue


        if content == 'else:':
            flat.append((indent, Node(ELSE, ln), ln))
            continue


        if content.startswith('{pop}'):
            pop_node, pop_err = _parse_popup(content, ln)
            if pop_node:
                if not pop_imported:
                    errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 弹窗语法需要先 import pop（在上一行加 import pop）'))
                    reported.add(ln)
                    flat.append((indent, None, ln))
                else:
                    flat.append((indent, pop_node, ln))
                continue
            if pop_err:
                errors.append((ln, pop_err))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue

            if not content.endswith('{pop}'):
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗块缺少结尾 {{pop}}（正确写法: {{pop}}<ti>标题<ti>...{{pop}}）'))
            else:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗块格式不对（正确写法: {{pop}}<ti>标题<ti><txt>内容<txt><bot>按钮<bot>{{pop}}）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content == '<pop>die<pop>':
            if not pop_imported:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 弹窗语法需要先 import pop（在上一行加 import pop）'))
            else:
                flat.append((indent, Node(DIE_POP, ln), ln))
            reported.add(ln)
            continue


        if re.search(r'<(ti|txt|txt2|bot|cil|h|L)\b[^>]*>', content):
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 弹窗标签必须写在 {{pop}}...{{pop}} 块内（例: {{pop}}<ti>标题<ti>{{pop}}）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*bm\s*/\s*(\d+|[A-Za-z_][A-Za-z0-9_]*)\s*/\s*(\d+|[A-Za-z_][A-Za-z0-9_]*)\s*$', content)
        if m:
            if not bm_imported:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 随机数语法需要先 import bm（在上一行加 import bm）'))
                reported.add(ln)
                flat.append((indent, None, ln))
            else:
                flat.append((indent, Node(BM_RAND, ln, name=m.group(1), lo=m.group(2), hi=m.group(3)), ln))
            continue


        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*input\s*\(\s*"([^"]*)"\s*\)\s*$', content)
        if m:
            flat.append((indent, Node(INPUT, ln, name=m.group(1), prompt=m.group(2)), ln))
            continue





        if content == 'open key':
            if not nudkey_imported:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 键盘检测需要先 import nud-key（在上一行加 import nud-key）'))
            else:
                flat.append((indent, Node(OPEN_KEY, ln), ln))
            reported.add(ln)
            continue
        if content == 'die key':
            if not nudkey_imported:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 键盘检测需要先 import nud-key（在上一行加 import nud-key）'))
            else:
                flat.append((indent, Node(DIE_KEY, ln), ln))
            reported.add(ln)
            continue
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*<key>\s*$', content)
        if m:
            if not nudkey_imported:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 键盘检测需要先 import nud-key（在上一行加 import nud-key）'))
                reported.add(ln)
                flat.append((indent, None, ln))
            else:
                flat.append((indent, Node(KEY_READ, ln, name=m.group(1)), ln))
            continue


        if content.startswith('bm/'):
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 随机数写法是: 变量名 = bm/最小/最大（例: x = bm/1/10）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/e/'):
            m = re.match(r'^/e/([A-Za-z_][A-Za-z0-9_]*)/e/(?:#(.*))?$', content)
            if m:
                tgt = m.group(1)
                stmt = (m.group(2) or '').strip()

                body = []
                if stmt:

                    sub = _parse_inline_stmt(stmt, ln, sm_imported)
                    if sub is None or not isinstance(sub, tuple) or sub[0] is None:
                        errors.append((ln, f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} 触碰事件语句无法识别: {stmt}'))
                        reported.add(ln)
                        flat.append((indent, None, ln))
                        continue
                    body = [sub[0]]
                flat.append((indent, Node(TOUCH, ln, target=tgt, body=body), ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 触碰事件写法: /e/按钮名或物品名/e/#print("...")（# 后是触碰时执行的语句）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/xym/'):
            if 'xym' not in _imported_libs:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} 坐标移动需要先 import xym（在上一行加 import xym）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue

            lib_node, lib_err = _try_lib_parse(content, ln, sm_imported, imported_libs)
            if lib_node is not None:
                flat.append((indent, lib_node, ln))
                continue
            if lib_err:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {lib_err}'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 坐标移动写法: /xym/名字/x+100 或 /xym/名字/y-50（x/y 后跟 +/-数字）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/bot/') or content.startswith('/p/'):
            attrs, bot_err = _parse_bot_line(content)
            if bot_err:
                errors.append((ln, bot_err))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            if attrs:
                ntype = BUTTON if attrs.get('clickable', True) else ITEM
                node = Node(ntype, ln, **attrs)
                flat.append((indent, node, ln))
                continue


        if content.startswith('/h/'):
            m = _HIDE_RE.match(content)
            if m:
                flat.append((indent, Node(HIDE, ln, target=m.group(1)), ln))
                continue

            inner = content[3:].rstrip('/')
            if inner and not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', inner):
                errors.append((ln, f'{ERR_TARGET[0]} {ERR_TARGET[1]} {content}（正确写法: /h/名字/h/，名字须字母开头）'))
            else:
                errors.append((ln, f'{ERR_BRACKET[0]} {ERR_BRACKET[1]} {content}（正确写法: /h/名字/h/，结尾别忘了 /h/）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/L/') or content.startswith('/l/'):
            m = _SHOW_RE.match(content)
            if m:
                flat.append((indent, Node(SHOW, ln, target=m.group(1)), ln))
                continue
            if _SHOW_CASE_RE.match(content):
                errors.append((ln, f'{ERR_CASE[0]} {ERR_CASE[1]} {content}（正确写法: /L/名字/L/，L 必须大写）'))
            else:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: /L/名字/L/，L 必须大写）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        m = _IMPORT_RE.match(content)
        if m:
            lib_name = m.group(1).lower()
            if lib_name in ('sm', 'slowmove'):

                sm_imported = True
                flat.append((indent, Node(IMPORT_SM, ln), ln))
                continue
            if lib_name == 'botlight':

                botlight_imported = True
                flat.append((indent, Node(IMPORT_BOTLIGHT, ln), ln))
                continue
            if lib_name == 'pop':

                pop_imported = True
                flat.append((indent, Node(IMPORT_POP, ln), ln))
                continue
            if lib_name == 'bm':

                bm_imported = True
                flat.append((indent, Node(IMPORT_BM, ln), ln))
                continue
            if lib_name == 'nud-if':

                nudif_imported = True
                flat.append((indent, Node(IMPORT_NUDIF, ln), ln))
                continue
            if lib_name == 'nud-key':

                nudkey_imported = True
                flat.append((indent, Node(IMPORT_NUDKEY, ln), ln))
                continue

            if load_lib(lib_name):
                imported_libs[lib_name] = get_lib(lib_name)
                _imported_libs.add(lib_name)
                flat.append((indent, Node(IMPORT_LIB, ln, lib_name=lib_name), ln))
                continue
            else:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} {content.strip()}（找不到语法库 "{lib_name}"，请检查 lib/ 目录下是否有 {lib_name}.py）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue


        if content.strip().lower().startswith('import'):
            if '//' in content:
                errors.append((ln, f'{ERR_DEPRECATED[0]} {ERR_DEPRECATED[1]} import 行不能带 // 注释了（请写成 ^注释^）：{content.strip()}'))
            else:
                errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} {content.strip()}（当前只支持 import sm / import slowmove / import botlight / import pop / import bm / import xym / import nud-if / import nud-key）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('sm:/m/'):
            m = _SM_MOVE_RE.match(content)
            if m:
                if not sm_imported:
                    errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} sm 滑动语法需要先 import sm（在第 {ln} 行之前加一行 import sm）'))
                    reported.add(ln)
                    flat.append((indent, None, ln))
                    continue
                x = _coord_node(m.group(2))
                y = _coord_node(m.group(3))
                flat.append((indent, Node(MOVE, ln, name=m.group(1), x=x, y=y, smooth=True), ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: sm:/m/名字/x=N/y=M）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/sm/'):
            m = _SM_MOVE2_RE.match(content)
            if m:
                if not sm_imported:
                    errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} /sm/ 滑动语法需要先 import slowmove（在第 {ln} 行之前加一行 import slowmove）'))
                    reported.add(ln)
                    flat.append((indent, None, ln))
                    continue
                x = _coord_node(m.group(2))
                y = _coord_node(m.group(3))
                flat.append((indent, Node(MOVE, ln, name=m.group(1), x=x, y=y, smooth=True), ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: /sm/名字/x=N/y=M）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        if content.startswith('/m/'):
            m = _MUSIC_PLAY_RE.match(content)
            if m:
                flat.append((indent, Node(MUSIC, ln, action='play', file=m.group(1)), ln))
                continue
            m = _MUSIC_VOL_RE.match(content)
            if m:
                flat.append((indent, Node(MUSIC, ln, action='volume', value=int(m.group(1))), ln))
                continue
            m = _MUSIC_SPEED_RE.match(content)
            if m:
                flat.append((indent, Node(MUSIC, ln, action='speed', value=float(m.group(1))), ln))
                continue
            m = _MUSIC_DIE_RE.match(content)
            if m:
                flat.append((indent, Node(MUSIC, ln, action='die'), ln))
                continue
            m = _MOVE_RE.match(content)
            if m:
                x = _coord_node(m.group(2))
                y = _coord_node(m.group(3))
                flat.append((indent, Node(MOVE, ln, name=m.group(1), x=x, y=y, smooth=False), ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: /m/名字/x=N/y=M 或音乐 /m/\"歌.mp3\"/m/）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        m = _WAIT_RE.match(content)
        if m:
            flat.append((indent, Node(WAIT, ln, seconds=float(m.group(1))), ln))
            continue



        if content.startswith('/def/'):
            dm = _DEF_RE.match(content)
            if not dm:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: /def/(名字)/v/参数#print(...)#print(...)）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            name = dm.group(1)
            rest = dm.group(2)

            params = []
            while True:
                pm = _DEF_PARAM_RE.match(rest)
                if not pm:
                    break
                params.append(pm.group(1))
                rest = rest[len(pm.group(0)):]




            j = i + 1
            while j < len(lines):
                n_raw = lines[j]
                n_stripped = n_raw.strip()

                if not n_stripped:
                    skip_lines.add(j)
                    j += 1
                    continue

                m_comm = re.match(r'^(.*?)\^([^^]*)\^$', n_stripped)
                if m_comm:
                    n_stripped = m_comm.group(1).strip()
                n_indent = len(n_raw) - len(n_raw.lstrip())

                if n_indent <= indent:
                    break
                rest += '#' + n_stripped
                skip_lines.add(j)
                j += 1




            j2 = i + 1
            while j2 < len(lines):
                n_stripped = lines[j2].strip()
                if not n_stripped:
                    j2 += 1
                    continue
                n_indent = len(lines[j2]) - len(lines[j2].lstrip())
                if n_indent > indent:
                    j2 += 1
                    continue
                if n_stripped.startswith('#') and rest == '':
                    errors.append((ln, f'函数 {name} 函数体为空：第 {j2+1} 行 "{n_stripped}" 行首 # 是 NUD 注释，不是函数体。函数体请写成：① 单行 /def/(a):#print("...") 或 ② 换行缩进 /def/(a):\n    print("...")'))
                    reported.add(ln)
                break


            body_nodes = []
            block_stack = []
            body_err = None
            for stmt in rest.split('#'):
                node, err = _parse_inline_stmt(stmt, ln, sm_imported)
                if err:
                    body_err = err
                    break
                if node is None:
                    continue
                if node.type == ELSE:

                    hit = None
                    for k in range(len(block_stack) - 1, -1, -1):
                        if block_stack[k][0].type == IF and block_stack[k][1] == 'if':
                            hit = k
                            break
                    if hit is None:
                        body_err = f'else 没有对应的 if'
                        break
                    block_stack[hit][0].else_body = []
                    block_stack[hit] = (block_stack[hit][0], 'else')
                    del block_stack[hit + 1:]
                    continue
                if block_stack:
                    parent, mode = block_stack[-1]
                    if mode == 'else':
                        parent.else_body.append(node)
                    else:
                        parent.body.append(node)
                else:
                    body_nodes.append(node)
                if node.type in (IF, FOR_N, FOR_C):
                    node.body = []
                    node.else_body = []
                    block_stack.append((node, 'if'))
            if body_err:
                errors.append((ln, f'{ERR_ARG[0]} {ERR_ARG[1]} 函数 {name} 的函数体第 {ln} 行有错: {body_err}'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            if not body_nodes:

                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} 函数 {name} 没有函数体（用 # 写语句，如 /def/(名字)#print("hi")）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            flat.append((indent, Node(FUNC_DEF, ln, name=name, params=params, body=body_nodes), ln))
            continue


        if content.startswith('def '):
            cm = _CALL_RE.match(content)
            if not cm:
                errors.append((ln, f'{ERR_ARG[0]} {ERR_ARG[1]} {content}（正确写法: def 名字 [/参数=值/参数=值]）'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            args = {}
            rest = (cm.group(2) or '').strip()
            arg_err = None
            while rest:
                am = _CALL_ARG_RE.match(rest)
                if not am:
                    arg_err = f'{ERR_ARG[0]} {ERR_ARG[1]} def 调用参数写错了: {rest}（正确写法: def 名字 /参数=值/参数=值）'
                    break
                args[am.group(1)] = am.group(2).strip()
                rest = rest[len(am.group(0)):].strip()
            if arg_err:
                errors.append((ln, arg_err))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            flat.append((indent, Node(FUNC_CALL, ln, name=cm.group(1), args=args), ln))
            continue


        if content.startswith('botlight_'):
            m = re.match(r'^botlight_([01])$', content)
            if m:
                if not botlight_imported:
                    errors.append((ln, f'{ERR_LIB[0]} {ERR_LIB[1]} botlight 需要先 import botlight（在第 {ln} 行之前加一行 import botlight）'))
                    reported.add(ln)
                    flat.append((indent, None, ln))
                    continue
                flat.append((indent, Node(BOTLIGHT, ln, value=int(m.group(1))), ln))
                continue
            errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {content}（正确写法: botlight_0 关闭高亮 / botlight_1 开启高亮）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$', content)
        if m:
            rsv = _name_reserved(m.group(1))
            if rsv:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} {rsv}'))
                reported.add(ln)
                flat.append((indent, None, ln))
                continue
            val = m.group(2).strip()

            concat_parts = _parse_concat_parts(val)
            if concat_parts:
                node = Node(ASSIGN, ln, name=m.group(1), value=None, concat=concat_parts)
            else:
                node = Node(ASSIGN, ln, name=m.group(1), value=val)
            flat.append((indent, node, ln))
            continue


        m_bad = re.match(r'^([a-zA-Z0-9_]+)\s*=\s*(.+)$', content)
        if m_bad:
            bad_name = m_bad.group(1)
            errors.append((ln, f'{ERR_IDENTITY[0]} {ERR_IDENTITY[1]} 变量名 \'{bad_name}\' 不合法'
                               f'（名字须字母开头，只用字母和数字，禁用下划线）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue


        lib_node, lib_err = _try_lib_parse(content, ln, sm_imported, imported_libs)
        if lib_node is not None:
            flat.append((indent, lib_node, ln))
            continue
        if lib_err:
            errors.append((ln, f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} {content}（{lib_err}）'))
            reported.add(ln)
            flat.append((indent, None, ln))
            continue

        flat.append((indent, None, ln))


    for indent, node, ln in flat:
        if node is None and ln not in reported:
            line_raw = lines[ln - 1].strip()


            if re.match(r'^[一-龥]', line_raw) or (line_raw.startswith('/') and re.search(r'[一-龥]', line_raw)):
                errors.append((ln, f'名字不能用中文（公告规则：变量名/按钮名/函数名只能字母开头，由字母、数字、下划线组成）: {line_raw}'))
            else:
                errors.append((ln, f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} {line_raw}'))


    btn_lines: dict = {}
    var_lines: dict = {}
    conflicted: set = set()

    for indent, node, ln in flat:
        if node is None:
            continue
        if node.type in (BUTTON, ITEM):
            nm = getattr(node, 'name', '')
            if nm in btn_lines and nm not in conflicted:

                errors.append((ln, f"{ERR_DOPPELGANGER[0]} {ERR_DOPPELGANGER[1]} 按钮名 '{nm}' 重复"
                                   f"（已在第 {btn_lines[nm]} 行声明），请换一个名字"))
                conflicted.add(nm)
                continue
            if nm in var_lines and nm not in conflicted:
                errors.append((ln, f"{ERR_DOPPELGANGER[0]} {ERR_DOPPELGANGER[1]} 按钮名 '{nm}' 和变量名冲突"
                                   f"（变量 {nm} 已在第 {var_lines[nm]} 行定义），请换一个名字"))
                conflicted.add(nm)
            btn_lines.setdefault(nm, ln)
        elif node.type == ASSIGN:
            nm = getattr(node, 'name', '')
            if nm in btn_lines and nm not in conflicted:
                errors.append((ln, f"{ERR_DOPPELGANGER[0]} {ERR_DOPPELGANGER[1]} 变量名 '{nm}' 和按钮名冲突"
                                   f"（按钮 {nm} 已在第 {btn_lines[nm]} 行声明），请换一个名字"))
                conflicted.add(nm)
            var_lines.setdefault(nm, ln)


    for indent, node, ln in flat:
        if node is not None and node.type in (HIDE, SHOW):
            tgt = getattr(node, 'target', '')
            if tgt not in btn_lines:
                if node.type == HIDE:
                    errors.append((ln, f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到名为 '{tgt}' 的东西，无法隐藏"
                                       f"（/h/ 只能隐藏已声明的按钮）"))
                else:
                    errors.append((ln, f"{ERR_GHOST[0]} {ERR_GHOST[1]} 找不到名为 '{tgt}' 的东西，无法显示"
                                       f"（/L/ 只能显示已声明的按钮）"))


    if pre_errors:
        errors.extend(pre_errors)

    if errors:
        errors.sort(key=lambda e: e[0])
        return None, errors





    block_head_types = (IF, FOR_N, FOR_C, ELSE)
    for idx, (indent, node, ln) in enumerate(flat):
        if node is None or node.type not in block_head_types:
            continue

        j = idx + 1
        while j < len(flat) and flat[j][0] is None and flat[j][1] is None:
            j += 1
        if j >= len(flat):
            continue
        nxt_indent, nxt_node, nxt_ln = flat[j]
        if nxt_node is None:
            continue

        if nxt_node.type in block_head_types:
            continue
        if nxt_indent <= indent:
            if node.type == ELSE:
                errors.append((nxt_ln, f'{ERR_INDENT[0]} {ERR_INDENT[1]} else 下面第 {nxt_ln} 行需要缩进 4 格'))
            else:
                errors.append((nxt_ln, f'{ERR_INDENT[0]} {ERR_INDENT[1]} 第 {nxt_ln} 行需要缩进 4 格（属于上面块的子语句）'))

    if errors:
        errors.sort(key=lambda e: e[0])
        return None, errors


    root = Node(BLOCK, -1)
    stack = [(root.body, -1)]

    for indent, node, ln in flat:
        while len(stack) > 1 and indent <= stack[-1][1]:
            stack.pop()
        parent_body = stack[-1][0]

        if node.type == IF:
            node.body = []
            node.else_body = []
            parent_body.append(node)
            stack.append((node.body, indent))
        elif node.type == ELSE:
            found = False
            for j in range(len(parent_body) - 1, -1, -1):
                if parent_body[j].type == IF:
                    if getattr(parent_body[j], 'else_body', None):

                        errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} else 重复（这个 if 已经有 else 了），请检查缩进'))
                    else:
                        stack.append((parent_body[j].else_body, indent))
                    found = True
                    break
            if not found:
                errors.append((ln, f'{ERR_SYNTAX[0]} {ERR_SYNTAX[1]} else 没有对应的 if'))
        elif node.type in (FOR_N, FOR_C, BUTTON, ITEM):
            node.body = []
            parent_body.append(node)
            stack.append((node.body, indent))
        else:
            parent_body.append(node)


    for indent, node, ln in flat:
        if node is not None and node.type == TOUCH:
            tgt = getattr(node, 'target', '')
            tbody = getattr(node, 'body', []) or []

            def _find(nodes):
                for n in nodes:
                    if n.type in (BUTTON, ITEM) and getattr(n, 'name', '') == tgt:
                        n.touch = list(tbody)
                        return True
                    if _find(getattr(n, 'body', None) or []):
                        return True
                    if _find(getattr(n, 'else_body', None) or []):
                        return True
                return False
            if not _find(root.body):
                errors.append((ln, f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到名为 '{tgt}' 的东西，无法绑定触碰事件（/e/ 要写在按钮/物品声明之后）"))


    def _check_hide_order(nodes, declared: set, in_handler: bool):
        for n in nodes:
            if n.type in (BUTTON, ITEM):
                declared.add(getattr(n, 'name', ''))
                _check_hide_order(n.body or [], set(declared), True)
            elif n.type in (HIDE, SHOW):
                tgt = getattr(n, 'target', '')
                if not in_handler and tgt in btn_lines and tgt not in declared:
                    verb = '隐藏' if n.type == HIDE else '显示'
                    mark = 'h' if n.type == HIDE else 'L'
                    err_hint = ERR_ENTITY if n.type == HIDE else ERR_GHOST
                    errors.append((n.line,
                                   f"{err_hint[0]} {err_hint[1]} 不能提前{verb} '{tgt}'（按钮 {tgt} 在第 {btn_lines[tgt]} 行"
                                   f"才声明，请把 /{mark}/{tgt}/{mark}/ 写到它后面）"))
            elif n.type in (IF, FOR_N, FOR_C):
                _check_hide_order(n.body or [], declared, in_handler)
                _check_hide_order(getattr(n, 'else_body', None) or [], declared, in_handler)

    _check_hide_order(root.body, set(), False)

    if errors:
        errors.sort(key=lambda e: e[0])
        return None, errors

    return root.body, []





def _smart_eq(a, b):

    if isinstance(a, str) and not isinstance(b, str):
        try:
            return float(a) == float(b)
        except ValueError:
            return False
    if isinstance(b, str) and not isinstance(a, str):
        try:
            return float(b) == float(a)
        except ValueError:
            return False
    return a == b


def _smart_neq(a, b):
    return not _smart_eq(a, b)


def _find_outside_quotes(s: str, token: str) -> int:


    i = 0
    n = len(s)
    quote = None
    while i < n:
        ch = s[i]
        if quote is not None:
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            continue
        if s.startswith(token, i):
            return i
        i += 1
    return -1


def _split_outside_quotes(s: str, sep: str = ','):

    parts = []
    cur = []
    i = 0
    n = len(s)
    quote = None
    while i < n:
        ch = s[i]
        if quote is not None:
            cur.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            cur.append(ch)
            i += 1
            continue
        if s.startswith(sep, i):
            parts.append(''.join(cur))
            cur = []
            i += len(sep)
            continue
        cur.append(ch)
        i += 1
    parts.append(''.join(cur))
    return parts


def eval_expr(expr: str, env: dict, nudif_ok: bool = None):
    s = expr.strip()

    m = re.match(r'^[xXyY]\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*$', s)
    if m:
        if not env.get('_xym'):
            return None, '读坐标 x(按钮)/y(按钮) 需要先 import xym（在上一行加 import xym）'
        btns = env.get('__buttons__')
        if not isinstance(btns, list):
            return None, f"读坐标 {s} 时找不到按钮（请先声明 /bot/ 按钮）"
        for b in btns:
            if b.get('name') == m.group(1):
                return b.get('x' if s[0].lower() == 'x' else 'y', 0), None
        return None, f"找不到按钮 '{m.group(1)}'"

    if '==' in s:
        return None, 'NUD 用单个 = 比较（如 if a=5:），不需要写 =='

    if nudif_ok is None:
        nudif_ok = bool(env.get('_nudif'))



    if nudif_ok:

        for sep in (' or ', ' OR '):
            idx = _find_outside_quotes(s, sep)
            if idx != -1:
                left = s[:idx]
                right = s[idx + len(sep):]
                lv, err = eval_expr(left, env, nudif_ok)
                if err:
                    return None, err
                if lv:
                    return True, None
                rv, err = eval_expr(right, env, nudif_ok)
                if err:
                    return None, err
                return bool(rv), None

        for sep in (' and ', ' AND '):
            idx = _find_outside_quotes(s, sep)
            if idx != -1:
                left = s[:idx]
                right = s[idx + len(sep):]
                lv, err = eval_expr(left, env, nudif_ok)
                if err:
                    return None, err
                if not lv:
                    return False, None
                rv, err = eval_expr(right, env, nudif_ok)
                if err:
                    return None, err
                return bool(rv), None

    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1], None

    try:
        return (float(s) if '.' in s else int(s)), None
    except ValueError:
        pass

    if s.isidentifier():
        if s in env:
            return env[s], None
        return None, f"变量 '{s}' 未定义"

    m = re.match(r'^(.+?)\s*!=\s*(.+)$', s)
    if m:
        lv, err = eval_expr(m.group(1).strip(), env, nudif_ok)
        if err:
            return None, err
        rv, err = eval_expr(m.group(2).strip(), env, nudif_ok)
        if err:
            return None, err
        return _smart_neq(lv, rv), None



    if '>=' not in s and '<=' not in s:
        m = re.match(r'^(.+?)\s*=\s*(.+)$', s)
        if m:
            lv, err = eval_expr(m.group(1).strip(), env, nudif_ok)
            if err:
                return None, err
            rv, err = eval_expr(m.group(2).strip(), env, nudif_ok)
            if err:
                return None, err
            return _smart_eq(lv, rv), None


    if nudif_ok:
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)\s*(>=|<=|>|<)\s*(.+)$', s)
        if m:
            name = m.group(1)
            op = m.group(2)
            v, err = eval_expr(m.group(3), env, nudif_ok)
            if err:
                return None, err
            if name not in env:
                return None, f"变量 '{name}' 未定义"
            lv = env[name]

            try:
                ln, rn = float(lv), float(v)
            except (TypeError, ValueError):
                return None, f'比较 {expr} 需要数字（当前 {name}={lv!r}, 右={v!r}）'
            if op == '>':
                return ln > rn, None
            if op == '<':
                return ln < rn, None
            if op == '>=':
                return ln >= rn, None
            return ln <= rn, None

    return None, f'无法求值: {expr}'





def _exec_assign(node: Node, env: dict):

    concat = getattr(node, 'concat', None)
    if concat:
        out = []
        for part in concat:
            if 'lit' in part:
                out.append(part['lit'])
            else:
                ref = part['ref']
                if ref not in env:
                    return f"变量 '{ref}' 未定义"
                out.append(str(env[ref]))
        env[node.name] = ''.join(out)
        return None

    val = node.value

    if val.startswith('[') and val.endswith(']'):
        inner = val[1:-1].strip()
        if inner == '':
            env[node.name] = []
            return None
        items = []
        for piece in _split_outside_quotes(inner):
            piece = piece.strip()
            if not piece:
                return f"列表 '{node.name}' 里有空元素，请检查逗号"
            if (piece.startswith('"') and piece.endswith('"')) or (piece.startswith("'") and piece.endswith("'")):
                items.append(piece[1:-1])
            else:
                try:
                    items.append(float(piece) if '.' in piece else int(piece))
                except ValueError:
                    if piece in env:
                        items.append(env[piece])
                    else:
                        return f"列表元素 '{piece}' 不是数字也不是已定义的变量"
        env[node.name] = items
        return None
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        env[node.name] = val[1:-1]
        return None
    try:
        env[node.name] = float(val) if '.' in val else int(val)
        return None
    except ValueError:
        pass
    arith = re.match(r'^(.+?)\s*([+-])\s*(.+)$', val)
    if arith:
        def _num_or_ref(expr):
            if (expr.startswith('"') and expr.endswith('"')) or (expr.startswith("'") and expr.endswith("'")):
                return expr[1:-1], True
            try:
                return (float(expr) if '.' in expr else int(expr)), True
            except ValueError:
                if expr in env:
                    return env[expr], True
                return None, False
        v1, ok1 = _num_or_ref(arith.group(1).strip())
        if not ok1:
            return f"变量 '{arith.group(1).strip()}' 未定义"
        v2, ok2 = _num_or_ref(arith.group(3).strip())
        if not ok2:
            return f"变量 '{arith.group(3).strip()}' 未定义"
        op = arith.group(2)
        if not isinstance(v1, (int, float)) or not isinstance(v2, (int, float)):
            return "加减运算仅支持数字类型"
        env[node.name] = v1 + v2 if op == '+' else v1 - v2
        return None
    if val in env:
        env[node.name] = env[val]
        return None
    return f"变量 '{val}' 未定义"


def _exec_print(node: Node, env: dict, output: list):

    concat = getattr(node, 'concat', None)
    if concat:
        out = []
        for part in concat:
            if 'lit' in part:
                out.append(part['lit'])
            else:
                ref = part['ref']
                if ref not in env:
                    return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 变量 '{ref}' 未定义"
                out.append(str(env[ref]))
        _emit_output(''.join(out), getattr(node, 'color', None), env, output)
        return None

    text = getattr(node, 'text', None)
    if text is not None:
        _emit_output(text, None, env, output)
        return None
    ref = getattr(node, 'ref', None)
    val = env.get(ref)
    if val is None:
        return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 变量 '{ref}' 未定义"

    li = getattr(node, 'list_index', None)
    if li is not None:
        if not isinstance(val, list):
            return f"{ERR_TYPE[0]} {ERR_TYPE[1]} '{ref}' 不是列表，不能用 print(int {li} {ref})"
        if li < 0 or li >= len(val):
            return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 列表 '{ref}' 没有第 {li} 个元素（范围 0~{len(val)-1}）"
        _emit_output(str(val[li]), getattr(node, 'color', None), env, output)
        return None
    if getattr(node, 'str_mode', False):

        if isinstance(val, list):
            _emit_output(','.join(str(x) for x in val), None, env, output)
        else:
            _emit_output(str(val), None, env, output)
    else:
        if isinstance(val, (int, float)):
            return f"{ERR_TYPE[0]} {ERR_TYPE[1]} print() 不能直接打印数字，请用 print(str {ref})"
        _emit_output(str(val), None, env, output)
    return None


def _emit_output(text, color, env, output):

    output.append((text, color))
    cb = env.get('_print_cb')
    if callable(cb):
        try:
            cb(text, color)
        except Exception:
            pass





def _run_nodes(nodes, env: dict, output: list, buttons: list, registry: list = None, moves: list = None, popups: list = None):
    if registry is None:
        registry = buttons
    if moves is None:
        moves = []
    if popups is None:
        popups = []

    if isinstance(nodes, list):
        i = 0
        while i < len(nodes):
            n = nodes[i]



            if n.type == MOVE and getattr(n, 'smooth', False) \
                    and i + 1 < len(nodes) and nodes[i + 1].type == WAIT:
                n.duration = nodes[i + 1].seconds
                nodes[i + 1].consumed = True
            err = _run_nodes(n, env, output, buttons, registry, moves, popups)
            if err:
                return err
            i += 1
        return None

    node = nodes

    if node.type == ASSIGN:
        return _exec_assign(node, env)

    if node.type == BM_RAND:

        import random as _rnd
        try:
            lo = env.get(node.lo) if node.lo in env else int(node.lo)
            hi = env.get(node.hi) if node.hi in env else int(node.hi)
        except (ValueError, TypeError):
            return f"随机数范围必须是数字（例: x = bm/1/10）"
        if not isinstance(lo, (int, float)) or not isinstance(hi, (int, float)):
            return f"随机数范围必须是数字（例: x = bm/1/10）"
        lo, hi = int(lo), int(hi)
        if lo > hi:
            lo, hi = hi, lo
        env[node.name] = _rnd.randint(lo, hi)
        return None

    if node.type == TOUCH:

        return None

    if node.type == POPUP:

        spec = dict(getattr(node, 'spec', {}) or {})
        popups.append({'action': 'open', 'spec': spec})
        return None

    if node.type == DIE_POP:

        popups.append({'action': 'die'})
        return None

    if node.type == PRINT:
        return _exec_print(node, env, output)

    if node.type == PRINT_C:

        if node.color is not None and not (30 <= int(node.color) <= 37):
            return f"{ERR_TYPE[0]} {ERR_TYPE[1]} 色号 {node.color} 超出范围（可用 30-37）"

        if getattr(node, 'concat', None):
            return _exec_print(node, env, output)

        if getattr(node, 'list_index', None) is not None:
            return _exec_print(node, env, output)

        if getattr(node, 'text', None) is not None:
            _emit_output(node.text, node.color, env, output)
            return None

        ref = getattr(node, 'ref', None)
        val = env.get(ref)
        if val is None:
            return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 变量 '{ref}' 未定义"
        if getattr(node, 'str_mode', False):

            if isinstance(val, list):
                _emit_output(','.join(str(x) for x in val), node.color, env, output)
            else:
                _emit_output(str(val), node.color, env, output)
        else:
            if isinstance(val, (int, float)):
                return f"{ERR_TYPE[0]} {ERR_TYPE[1]} print() 不能直接打印数字，请用 print(str {ref})"
            _emit_output(str(val), node.color, env, output)
        return None

    if node.type == IF:
        val, err = eval_expr(node.condition, env)
        if err:
            return err
        if val:
            return _run_nodes(node.body, env, output, buttons, registry, moves, popups)
        return _run_nodes(node.else_body, env, output, buttons, registry, moves, popups)

    if node.type == FOR_N:

        n = node.count
        if n is None and node.count_ref:
            val, err = eval_expr(node.count_ref, env)
            if err:
                return err
            if not isinstance(val, (int, float)):

                return f"for({node.count_ref}) 不是数字，没法按次数循环"
            n = int(val)
            if n < 0:
                n = 0
        n = n or 0
        if n > 10000:

            return f'{ERR_LOOP[0]} {ERR_LOOP[1]} for({n}) 超过 10000 次上限，请用 10000 以内的次数'
        for _ in range(n):
            err = _run_nodes(node.body, env, output, buttons, registry, moves, popups)
            if err:
                return err
        return None

    if node.type == FOR_C:
        guard = 10000
        while guard > 0:
            val, err = eval_expr(node.condition, env)
            if err:
                return err
            if val:
                break
            err = _run_nodes(node.body, env, output, buttons, registry, moves, popups)
            if err:
                return err
            guard -= 1
        if guard == 0:
            return f'{ERR_LOOP[0]} {ERR_LOOP[1]} 条件循环超过 10000 次自动停止（条件可能永远不成立）'
        return None

    if node.type in (BUTTON, ITEM):
        btn = {k: getattr(node, k, v) for k, v in BUTTON_DEFAULTS.items()}
        btn['color'] = int(btn['color']) if btn['color'] is not None else BUTTON_DEFAULTS['color']
        if not (30 <= btn['color'] <= 37):

            return f"{ERR_TYPE[0]} {ERR_TYPE[1]} 按钮色号 {btn['color']} 超出范围（可用 30-37）"
        btn['x'] = int(btn['x'] or 0)
        btn['y'] = int(btn['y'] or 0)
        btn['image'] = btn['image'] or None
        btn['text_kind'] = btn['text_kind'] or 'lit'
        btn['hidden'] = bool(btn['hidden'])
        btn['clickable'] = bool(btn.get('clickable', True))
        btn['body'] = node.body or []
        btn['touch'] = getattr(node, 'touch', None) or []
        buttons.append(btn)
        if registry is not buttons:
            registry.append(btn)
        return None

    if node.type == HIDE:
        target = getattr(node, 'target', '')
        for b in registry:
            if b.get('name') == target:
                b['hidden'] = True
                return None
        return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到名为 '{target}' 的东西，无法隐藏"

    if node.type == SHOW:
        target = getattr(node, 'target', '')
        for b in registry:
            if b.get('name') == target:
                b['hidden'] = False
                return None
        return f"{ERR_GHOST[0]} {ERR_GHOST[1]} 找不到名为 '{target}' 的东西，无法显示"

    if node.type == MUSIC:


        action = getattr(node, 'action', 'play')
        data = {}
        if action == 'play':
            data = {'file': getattr(node, 'file', '')}
        elif action in ('volume', 'speed'):
            data = {'value': getattr(node, 'value', 0)}
        cb = env.get('_music_cb')
        if callable(cb):
            try:
                cb(action, data)
            except Exception:
                pass
        else:
            if action == 'play':
                _emit_output(f'[音乐] 播放 {data.get("file", "")}（CLI 无音频）', None, env, output)
            elif action == 'die':
                _emit_output('[音乐] 暂停', None, env, output)
        return None

    if node.type == MOVE:

        lib_info = get_lib('move')
        if lib_info and lib_info['executor']:
            return lib_info['executor'](node, env, registry, moves)

        name = getattr(node, 'name', '')
        x = _clamp(_parse_coord(getattr(node, 'x', 0), env), X_MIN, X_MAX)
        y = _clamp(_parse_coord(getattr(node, 'y', 0), env), Y_MIN, Y_MAX)
        smooth = getattr(node, 'smooth', False)
        for b in registry:
            if b.get('name') == name:
                if not smooth:
                    b['x'] = x
                    b['y'] = y
                else:
                    moves.append({'name': name, 'x': x, 'y': y, 'smooth': True,
                                  'duration': getattr(node, 'duration', None)})
                return None
        return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到名为 '{name}' 的按钮，无法移动"

    if node.type == IMPORT_SM:
        return None

    if node.type == IMPORT_LIB:

        if getattr(node, 'lib_name', '') == 'xym':
            env['_xym'] = True
        return None

    if node.type == IMPORT_NUDIF:

        env['_nudif'] = True
        return None

    if node.type == MULTI:

        for sub in getattr(node, 'body', []) or []:
            err = _run_nodes(sub, env, output, buttons, registry, moves, popups)
            if err:
                return err
        return None

    if node.type == INPUT:

        prompt = getattr(node, 'prompt', '')
        cb = env.get('_input_cb')
        try:
            if callable(cb):
                val = cb(prompt)
            else:
                val = input(prompt)
        except Exception:
            val = ''
        env[node.name] = val
        return None

    if node.type == IMPORT_NUDKEY:

        env['_nudkey'] = True
        return None

    if node.type == OPEN_KEY:

        if env.get('_key_open'):
            return None
        env['_key_open'] = True
        env['_key_buf'] = ''

        cb = env.get('_key_start_cb')
        if callable(cb):
            cb()
        return None

    if node.type == KEY_READ:


        cb = env.get('_key_read_cb')
        if callable(cb):
            buf = cb()
        else:
            buf = env.get('_key_buf', '')
        env[node.name] = buf
        env['_key_buf'] = ''
        return None

    if node.type == DIE_KEY:

        env['_key_open'] = False
        env['_key_buf'] = ''
        cb = env.get('_key_stop_cb')
        if callable(cb):
            cb()
        return None

    if node.type == IMPORT_BOTLIGHT:

        env['botlight'] = 1
        return None

    if node.type == BOTLIGHT:
        env['botlight'] = node.value
        return None

    if node.type == WAIT:

        if getattr(node, 'consumed', False):
            return None
        secs = node.seconds
        if secs > 3600:

            return f'{ERR_LOOP[0]} {ERR_LOOP[1]} wait({secs}) 超过 3600 秒上限，请用 3600 以内的秒数'
        time.sleep(secs)
        return None

    if node.type == FUNC_DEF:

        funcs = env.setdefault('__funcs__', {})
        funcs[node.name] = node
        return None

    if node.type == FUNC_CALL:
        funcs = env.get('__funcs__', {})
        f = funcs.get(node.name)
        if f is None:
            return f"{ERR_ENTITY[0]} {ERR_ENTITY[1]} 找不到自定义函数 '{node.name}'（请先 /def/ 定义它）"


        saved = {}
        for pname, pval in node.args.items():
            if pname not in f.params:
                return f"{ERR_ARG[0]} {ERR_ARG[1]} 函数 '{node.name}' 没有参数 '{pname}'（可用参数: {f.params or '无'}）"
            val, err = eval_expr(pval, env)
            if err:
                return f"{ERR_ARG[0]} {ERR_ARG[1]} 函数 '{node.name}' 参数 {pname} 求值失败: {err}"
            saved[pname] = (pname in env, env.get(pname))
            env[pname] = val
        err = _run_nodes(f.body, env, output, buttons, registry, moves, popups)

        for pname, (existed, old) in saved.items():
            if existed:
                env[pname] = old
            else:
                env.pop(pname, None)
        return err


    lib_name = getattr(node, 'lib', None)
    if lib_name:
        lib_info = get_lib(lib_name)
        if lib_info and callable(lib_info.get('executor')):
            return lib_info['executor'](node, env, registry, moves, output)

    return None





def run_nud(code: str, extra_env: dict = None):


    ast, errors = parse(code)
    if errors:
        return [], errors, [], {}, [], []

    env: dict = {'ver': NUD_VERSION}
    if extra_env:
        env.update(extra_env)
    output: list = []
    buttons: list = []
    moves: list = []

    env['__buttons__'] = buttons
    popups: list = []

    try:
        err = _run_nodes(ast, env, output, buttons, moves=moves, popups=popups)
        if err:
            return output, [(-1, err)], buttons, env, moves, popups
    except KeyboardInterrupt:
        return output, [(-1, '用户中断 (Ctrl+C)')], buttons, env, moves, popups
    except Exception as e:
        return output, [(-1, f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} 运行时错误: {e}')], buttons, env, moves, popups

    return output, [], buttons, env, moves, popups


def run_handler(body, env: dict, output: list, buttons: list, registry: list = None, moves: list = None, popups: list = None):

    if moves is None:
        moves = []
    if popups is None:
        popups = []
    try:
        return _run_nodes(body, env, output, buttons, registry, moves, popups)
    except Exception as e:
        return f'{ERR_SIGNAL[0]} {ERR_SIGNAL[1]} 运行时错误: {e}'
