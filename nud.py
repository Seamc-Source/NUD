





import sys
import os


from nud_core import parse, run_nud, Color, NUD_VERSION

os.system('color')


def pause(msg: str = '按 Enter 键退出...') -> None:






    try:
        input(msg)
    except (EOFError, KeyboardInterrupt):
        pass


def main() -> None:
    if len(sys.argv) < 2:
        print(f'NUD 解释器 v{NUD_VERSION}')
        print('用法: nud.py 程序.und')
        sys.exit(1)

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f'文件不存在: {path}')
        sys.exit(1)

    with open(path, 'r', encoding='utf-8') as f:
        source = f.read()

    output, errors, buttons, env, moves, popups = run_nud(source)


    for text, color in output:
        if color is not None:
            print(Color.apply(text, color))
        else:
            print(text)


    if errors:
        print('')
        for ln, msg in errors:
            if ln and ln > 0:
                print(f'  [错误] 第 {ln} 行: {msg}')
            else:
                print(f'  [错误] {msg}')
        pause()
        sys.exit(1)


    if buttons:
        print('')
        for b in buttons:

            img = b.get('image') or '无'

            state = ' [已隐藏]' if b.get('hidden') else ''
            touch_mark = ' [有触碰事件]' if b.get('touch') else ''
            print(f'[按钮] /bot/name={b.get("name")}/txt="{b.get("text")}"'
                  f'/x={b.get("x", 0)}/y={b.get("y", 0)} 图={img}{state}{touch_mark}')


    if popups:
        print('')
        for ev in popups:
            if isinstance(ev, dict) and ev.get('action') == 'die':
                print('  [弹窗] 关闭 <pop>die<pop>')
                continue
            p = ev.get('spec') if isinstance(ev, dict) and 'spec' in ev else ev
            title = p.get('title') or '(无标题)'
            print(f'  [弹窗] 打开 {title}')
            for line in p.get('lines', []):
                print(f'          {line["text"]}')
            if p.get('buttons'):
                print(f'          按钮: {", ".join(b["text"] for b in p["buttons"])}')
            if p.get('toggle'):
                print(f"          双态: 隐藏='{p['toggle']['hide']}' / 显示='{p['toggle']['show']}'")
            if p.get('height'):
                print(f"          尺寸: {p['height']}x{p['width']}")

    print('')
    pause()


if __name__ == '__main__':
    main()
