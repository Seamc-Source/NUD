






import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog, ttk
import os

from nud_core import parse, run_nud, run_handler, Color, NUD_VERSION, CHANGELOG

DEFAULT_CODE = """/being/
^欢迎使用NUD，由door工作室打造的全新编程语言^
import move
/bot/hello/txt/"你好"/c=31/x=0/y=0
    print("你点了我！")c=32"""

class NUDEditor:


    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"NUD 编辑器 v{NUD_VERSION} — New User's Dream")
        self.root.geometry("900x650")
        self.root.configure(bg='#1e1e1e')


        self.current_file = None

        self._buttons = []

        self._bot_widgets = {}

        self._env = {}

        self._running = False

        self._suggest = None
        self._suggest_list = None
        self._suggest_prefix = ''
        self._suggest_items = []

        self._key_buf = ''
        self._key_listening = False

        self._fullscreen = False
        self._fs_exit = None

        self.setup_ui()
        self.show_welcome()
        self._refresh_project()

    def setup_ui(self):


        toolbar = tk.Frame(self.root, bg='#252526', height=36)
        toolbar.pack(side='top', fill='x')
        toolbar.pack_propagate(False)
        self._toolbar = toolbar


        title_lbl = tk.Label(toolbar, text="NUD", bg='#252526', fg='#569cd6',
                             font=('Consolas', 12, 'bold'))
        title_lbl.pack(side='left', padx=(10, 2))
        subtitle_lbl = tk.Label(toolbar, text=f"v{NUD_VERSION} · 新手编程的梦", bg='#252526', fg='#6a9955',
                                font=('Consolas', 9))
        subtitle_lbl.pack(side='left')


        self.file_label = tk.Label(toolbar, text="未命名.und", bg='#252526', fg='#888',
                                   font=('Consolas', 9))
        self.file_label.pack(side='left', padx=(20, 0))


        btn_style = {'bg': '#3c3c3c', 'fg': '#ccc', 'activebackground': '#4e4e4e',
                     'activeforeground': '#fff', 'relief': 'flat', 'font': ('Consolas', 9),
                     'cursor': 'hand2'}

        changelog_btn = tk.Button(toolbar, text="📜 更新日志", command=self.show_changelog, **btn_style)
        changelog_btn.pack(side='right', padx=(2, 2), pady=4)

        open_btn = tk.Button(toolbar, text="📂 打开", command=self.open_file, **btn_style)
        open_btn.pack(side='right', padx=(2, 2), pady=4)

        save_btn = tk.Button(toolbar, text="💾 保存", command=self.save_file, **btn_style)
        save_btn.pack(side='right', padx=(2, 2), pady=4)

        run_btn = tk.Button(toolbar, text="▶ 运行", command=self.run_code,
                            bg='#0e6b27', fg='white', activebackground='#148b34',
                            activeforeground='white', relief='flat',
                            font=('Consolas', 9, 'bold'), cursor='hand2')
        run_btn.pack(side='right', padx=(2, 10), pady=4)


        quickrun_btn = tk.Button(toolbar, text="🎬 一键运行", command=self.quick_run,
                                 bg='#7c3aed', fg='white', activebackground='#8b5cf6',
                                 activeforeground='white', relief='flat',
                                 font=('Consolas', 9, 'bold'), cursor='hand2')
        quickrun_btn.pack(side='right', padx=(2, 4), pady=4)


        main_frame = tk.Frame(self.root, bg='#1e1e1e')
        main_frame.pack(side='top', fill='both', expand=True)
        self._main_frame = main_frame
        self._fullscreen = False


        project_frame = tk.Frame(main_frame, bg='#1e1e1e', width=200)
        project_frame.pack(side='left', fill='y')
        project_frame.pack_propagate(False)
        self._project_frame = project_frame


        proj_header = tk.Frame(project_frame, bg='#252526')
        proj_header.pack(side='top', fill='x')
        proj_label = tk.Label(proj_header, text="  📁 项目", bg='#252526', fg='#888',
                              font=('Consolas', 9), anchor='w')
        proj_label.pack(side='left', fill='x', expand=True)
        refresh_btn = tk.Button(proj_header, text='🔄', command=self._refresh_project,
                                bg='#252526', fg='#ccc', activebackground='#4e4e4e',
                                activeforeground='#fff', relief='flat', font=('Consolas', 9),
                                cursor='hand2', bd=0)
        refresh_btn.pack(side='right', padx=(0, 4), pady=2)


        self.project_tree = ttk.Treeview(project_frame, show='tree')
        self.project_tree.pack(side='top', fill='both', expand=True)
        style = ttk.Style()
        try:
            style.theme_use('clam')
            style.configure('Treeview', background='#1e1e1e', fieldbackground='#1e1e1e',
                            foreground='#d4d4d4', rowheight=22)
            style.configure('Treeview.Item', background='#1e1e1e')
            style.map('Treeview', background=[('selected', '#094771')],
                      foreground=[('selected', 'white')])
        except Exception:
            pass
        self.project_tree.bind('<<TreeviewOpen>>', self._on_project_open)
        self.project_tree.bind('<Double-1>', self._on_project_dblclick)
        self.project_tree.bind('<Button-3>', self._on_project_rightclick)


        self._pinned = set()
        self._load_pinned()


        choose_btn = tk.Button(project_frame, text="📂 选择项目文件夹",
                               command=self._choose_project_dir,
                               bg='#3c3c3c', fg='#ccc', activebackground='#4e4e4e',
                               activeforeground='#fff', relief='flat',
                               font=('Consolas', 9), cursor='hand2')
        choose_btn.pack(side='bottom', fill='x', padx=4, pady=4)


        self.project_root = os.path.dirname(os.path.abspath(__file__))


        left_frame = tk.Frame(main_frame, bg='#1e1e1e', width=450)
        left_frame.pack(side='left', fill='both', expand=True)
        left_frame.pack_propagate(False)
        self._left_frame = left_frame


        editor_label = tk.Label(left_frame, text="   代码编辑器", bg='#252526', fg='#888',
                                font=('Consolas', 9), anchor='w')
        editor_label.pack(side='top', fill='x')


        editor_container = tk.Frame(left_frame, bg='#1e1e1e')
        editor_container.pack(side='top', fill='both', expand=True)


        self.line_numbers = tk.Text(editor_container, width=4, bg='#252526', fg='#555',
                                    font=('Consolas', 11), relief='flat',
                                    state='disabled', takefocus=0)
        self.line_numbers.pack(side='left', fill='y')


        self.editor = tk.Text(editor_container, bg='#1e1e1e', fg='#d4d4d4',
                              insertbackground='white', relief='flat',
                              font=('Consolas', 11), wrap='none',
                              undo=True, tabs=('4c',))
        self.editor.pack(side='left', fill='both', expand=True)


        self.editor.tag_configure('kw_entry', foreground='#4ec9b0')
        self.editor.tag_configure('kw_bot', foreground='#c586c0')
        self.editor.tag_configure('kw_item', foreground='#b5cea8')
        self.editor.tag_configure('kw_def', foreground='#dcdcaa')
        self.editor.tag_configure('kw_print', foreground='#569cd6')
        self.editor.tag_configure('kw_wait', foreground='#6a9955')
        self.editor.tag_configure('kw_import', foreground='#ce9178')
        self.editor.tag_configure('kw_move', foreground='#9cdcfe')
        self.editor.tag_configure('kw_hide', foreground='#b5cea8')
        self.editor.tag_configure('kw_show', foreground='#4ec9b0')
        self.editor.tag_configure('kw_ctrl', foreground='#c586c0')
        self.editor.tag_configure('kw_str', foreground='#ce9178')
        self.editor.tag_configure('kw_err', foreground='#f44747')


        editor_scroll = tk.Scrollbar(editor_container, command=self._on_scroll)
        editor_scroll.pack(side='right', fill='y')
        self.editor.configure(yscrollcommand=self._sync_scroll)
        self.line_numbers.configure(yscrollcommand=editor_scroll.set)


        self.editor.bind('<KeyRelease>', self._on_key)
        self.editor.bind('<MouseWheel>', self._on_mousewheel)
        self.editor.bind('<Button-4>', self._on_mousewheel)
        self.editor.bind('<Button-5>', self._on_mousewheel)
        self.editor.bind('<Control-Return>', lambda e: self.run_code())
        self.editor.bind('<Tab>', self._insert_tab)
        self.editor.bind('<Up>', self._on_arrow_up)
        self.editor.bind('<Down>', self._on_arrow_down)
        self.editor.bind('<Escape>', self._close_suggest)
        self.editor.bind('<Return>', self._on_enter)


        output_label = tk.Label(left_frame, text="  📋 输出", bg='#252526', fg='#888',
                                font=('Consolas', 9), anchor='w')
        output_label.pack(side='top', fill='x')


        self.output = tk.Text(left_frame, bg='#1a1a2e', fg='#d4d4d4', height=10,
                              font=('Consolas', 10), relief='flat', wrap='word',
                              state='disabled')
        self.output.pack(side='top', fill='both', expand=False)


        self.output.tag_configure('error', foreground='#f44747')
        self.output.tag_configure('success', foreground='#6a9955')
        self.output.tag_configure('info', foreground='#888')
        self.output.tag_configure('c30', foreground='#c0c0c0')
        self.output.tag_configure('c31', foreground='#f44747')
        self.output.tag_configure('c32', foreground='#6a9955')
        self.output.tag_configure('c33', foreground='#dcdcaa')
        self.output.tag_configure('c34', foreground='#569cd6')
        self.output.tag_configure('c35', foreground='#c586c0')
        self.output.tag_configure('c36', foreground='#4ec9b0')
        self.output.tag_configure('c37', foreground='#c0c0c0')


        right_frame = tk.Frame(main_frame, bg='#1e1e1e', width=450)
        right_frame.pack(side='right', fill='both', expand=True)
        right_frame.pack_propagate(False)
        self._right_frame = right_frame

        stage_label = tk.Label(right_frame,
                               text="  🎯 舞台  (Scratch 坐标 x:-240~240, y:-180~180)",
                               bg='#252526', fg='#888', font=('Consolas', 9), anchor='w')
        stage_label.pack(side='top', fill='x')


        self.stage = tk.Canvas(right_frame, bg='#0e0e1a', highlightthickness=0)
        self.stage.pack(side='top', fill='both', expand=True)
        self.stage.bind('<Configure>', lambda e: self._draw_stage_grid())


        self.status_bar = tk.Label(self.root, text=f"NUD v{NUD_VERSION}  |  行数: 0",
                                   bg='#007acc', fg='white', font=('Consolas', 9), anchor='w')
        self.status_bar.pack(side='bottom', fill='x')


    def quick_run(self):

        if self._fullscreen:
            return
        self._fullscreen = True

        self._toolbar.pack_forget()
        self._project_frame.pack_forget()
        self._left_frame.pack_forget()
        self.status_bar.pack_forget()

        self._right_frame.pack_forget()
        self._right_frame.pack(side='top', fill='both', expand=True)

        self._fs_exit = tk.Button(self.root, text='✖ 退出 (Esc)', command=self.quick_exit,
                                  bg='#f44747', fg='white', activebackground='#ff6b6b',
                                  activeforeground='white', relief='flat',
                                  font=('Consolas', 9, 'bold'), cursor='hand2')
        self._fs_exit.place(x=10, y=10)

        self.root.bind('<Escape>', lambda e: self.quick_exit())

        self.root.after(100, self.run_code)

    def quick_exit(self):

        if not self._fullscreen:
            return
        self._fullscreen = False
        try:
            self._fs_exit.destroy()
        except Exception:
            pass
        self.root.unbind('<Escape>')

        self._right_frame.pack_forget()
        self._toolbar.pack(side='top', fill='x')
        self._project_frame.pack(side='left', fill='y')
        self._left_frame.pack(side='left', fill='both', expand=True)
        self._right_frame.pack(side='right', fill='both', expand=True)
        self.status_bar.pack(side='bottom', fill='x')

    def _on_scroll(self, *args):

        self.editor.yview(*args)
        self.line_numbers.yview(*args)

    def _sync_scroll(self, first, last):

        self.editor.yview_moveto(first)
        self.line_numbers.yview_moveto(first)

    def _on_mousewheel(self, event):

        if event.num == 4:
            self.editor.yview_scroll(-1, 'units')
        elif event.num == 5:
            self.editor.yview_scroll(1, 'units')
        else:
            self.editor.yview_scroll(int(-1 * (event.delta / 120)), 'units')
        self.line_numbers.yview_moveto(self.editor.yview()[0])
        return 'break'

    def _insert_tab(self, event):

        if self._suggest and self._suggest.winfo_ismapped():
            return self._accept_suggest(event)
        self.editor.insert('insert', '    ')
        return 'break'

    def _on_key(self, event=None):

        self.update_line_numbers(event)

        if hasattr(self, '_hl_after') and self._hl_after:
            self.root.after_cancel(self._hl_after)
        self._hl_after = self.root.after(300, self._highlight_code)

        if event and event.keysym and len(event.keysym) == 1 and (event.keysym.isalnum() or event.keysym == '/'):
            if hasattr(self, '_cp_after') and self._cp_after:
                self.root.after_cancel(self._cp_after)
            self._cp_after = self.root.after(120, self._maybe_suggest)
        elif event and event.keysym in ('BackSpace',):
            self._close_suggest()
        else:
            self._close_suggest()

    def _highlight_code(self):

        self._hl_after = None
        content = self.editor.get('1.0', 'end-1c')
        if not content.strip():
            return


        for tag in ('kw_entry', 'kw_bot', 'kw_item', 'kw_def', 'kw_print', 'kw_wait',
                    'kw_import', 'kw_move', 'kw_hide', 'kw_show', 'kw_ctrl', 'kw_str', 'kw_err'):
            self.editor.tag_remove(tag, '1.0', 'end')

        lines = content.split('\n')



        err_lines = set()
        try:
            _, errs = parse(content)
            for ln, msg in (errs or []):
                if ln and ln > 0 and '无法识别' in msg:
                    err_lines.add(ln)
        except Exception:
            pass


        for i, raw_line in enumerate(lines):
            ln = i + 1

            if ln in err_lines:
                self.editor.tag_add('kw_err', f'{ln}.0', f'{ln}.end')
                continue
            line = raw_line.strip()
            if not line:
                continue

            off = raw_line.index(line)
            start = lambda c: f'{ln}.{off + c}'


            if line.startswith('/being/'):
                self.editor.tag_add('kw_entry', start(0), start(len('/being/')))

            elif line.startswith('/def/'):
                self.editor.tag_add('kw_def', start(0), start(line.find('(') + 1) if '(' in line else start(6))
            elif line.startswith('def '):
                self.editor.tag_add('kw_def', start(0), start(4))

            elif line.startswith('/bot/'):
                self.editor.tag_add('kw_bot', start(0), start(5))

            elif line.startswith('/p/'):
                self.editor.tag_add('kw_item', start(0), start(3))

            elif line.startswith('/h/'):
                self.editor.tag_add('kw_hide', start(0), start(3))

            elif line.startswith('/L/'):
                self.editor.tag_add('kw_show', start(0), start(3))

            elif line.startswith('/sm/') or line.startswith('sm:/m/'):
                self.editor.tag_add('kw_move', start(0), start(5))
            elif line.startswith('/m/'):
                self.editor.tag_add('kw_move', start(0), start(3))


            for kw in ('print', 'wait', 'import', 'if', 'for', 'else', 'str'):
                idx = 0
                while True:
                    pos = line.find(kw, idx)
                    if pos == -1:
                        break

                    before = line[pos - 1] if pos > 0 else ' '
                    after = line[pos + len(kw)] if pos + len(kw) < len(line) else ' '
                    if not (before.isalnum() or before == '_') and not (after.isalnum() or after == '_'):
                        tag = {'print': 'kw_print', 'wait': 'kw_wait', 'import': 'kw_import',
                               'if': 'kw_ctrl', 'for': 'kw_ctrl', 'else': 'kw_ctrl',
                               'str': 'kw_str'}[kw]

                        prefix = line[:pos]
                        if prefix.count('"') % 2 == 0 and prefix.count("'") % 2 == 0:
                            self.editor.tag_add(tag, start(pos), start(pos + len(kw)))
                    idx = pos + len(kw)



    _KEY_NAMES = ['w', 'a', 's', 'd', '上', '下', '左', '右', '空格', '回车', '上档',
                  'Left', 'Right', 'Up', 'Down', 'space', 'Return', 'Escape', 'Tab']

    _SUGGESTIONS = [
        ('/being/', '程序入口'),
        ('/bot/A/txt/"A"/x=0/y=0', '按钮'),
        ('/p/A/txt/"A"/x=0/y=0', '物品'),
        ('/def/(A)#', '自定义函数'),
        ('/h/A/h/', '隐藏'),
        ('/L/A/L/', '显示（L 必须大写）'),
        ('/m/A/x=0/y=0', '瞬移'),
        ('/sm/A/x=0/y=0', '滑动'),
        ('print("A")', '输出文字'),
        ('print(str A)', '打印变量'),
        ('wait(1)', '等待'),
        ('import sm', '导入滑动库'),
        ('import slowmove', '导入滑动库'),
        ('def A /v=1', '调用函数'),
        ('if A:', '条件判断'),
        ('for A:', '循环'),
        ('else:', '否则'),
        ('str A', '转字符串'),
    ]

    def _maybe_suggest(self):

        self._cp_after = None
        idx = self.editor.index('insert')
        line_start = f'{idx.split(".")[0]}.0'
        line_text = self.editor.get(line_start, idx)


        import re as _re
        km = _re.search(r'key\(([a-zA-Z0-9_]*)$', line_text)
        if km:
            self._suggest_prefix = km.group(1)
            self._suggest_items = [(f'key({k})', f'按键 {k}') for k in self._KEY_NAMES
                                   if k.startswith(km.group(1))]
            if self._suggest_items:
                self._show_suggest()
            else:
                self._close_suggest()
            return


        m = _re.search(r'([a-zA-Z0-9_/]*)$', line_text)
        prefix = m.group(1) if m else ''
        if not prefix:
            self._close_suggest()
            return


        p = prefix.lower()
        matches = [item for item in self._SUGGESTIONS if item[0].lower().startswith(p)]
        if not matches:
            self._close_suggest()
            return


        if len(matches) == 1 and matches[0][0].lower() == p:
            self._close_suggest()
            return

        self._suggest_prefix = prefix
        self._suggest_items = matches
        self._show_suggest()

    def _show_suggest(self):

        if self._suggest is None:
            self._suggest = tk.Toplevel(self.root)
            self._suggest.overrideredirect(True)
            self._suggest.configure(bg='#252526')
            self._suggest_list = tk.Listbox(
                self._suggest, bg='#2d2d2d', fg='#d4d4d4', selectbackground='#094771',
                selectforeground='white', relief='flat', font=('Consolas', 10),
                highlightthickness=1, highlightbackground='#3c3c3c', activestyle='none',
                exportselection=False, width=36, height=8)
            self._suggest_list.pack(fill='both', expand=True)
            self._suggest_list.bind('<Button-1>', self._accept_suggest)
            self._suggest_list.bind('<Double-Button-1>', self._accept_suggest)

            self.editor.bind('<Button-1>', self._close_suggest_on_click, add=True)

        lst = self._suggest_list
        lst.delete(0, 'end')
        for code, desc in self._suggest_items:
            lst.insert('end', f'{code}    · {desc}')
        lst.selection_clear(0, 'end')
        lst.selection_set(0)
        lst.activate(0)


        bbox = self.editor.bbox('insert')
        if bbox:
            x = self.editor.winfo_rootx() + bbox[0]
            y = self.editor.winfo_rooty() + bbox[1] + bbox[3] + 2
        else:
            x, y = self.editor.winfo_rootx() + 20, self.editor.winfo_rooty() + 40
        self._suggest.geometry(f'+{x}+{y}')
        self._suggest.deiconify()
        self._suggest.lift()

    def _close_suggest_on_click(self, event=None):
        self._close_suggest()

    def _close_suggest(self, event=None):

        if self._suggest:
            self._suggest.withdraw()
        self._suggest_prefix = ''
        self._suggest_items = []

    def _accept_suggest(self, event=None):

        if not self._suggest_items or self._suggest is None:
            self._close_suggest()
            return 'break'
        sel = self._suggest_list.curselection()
        if not sel:
            self._close_suggest()
            return 'break'
        item, _desc = self._suggest_items[sel[0]]


        idx = self.editor.index('insert')
        line_start = f'{idx.split(".")[0]}.0'
        line_text = self.editor.get(line_start, idx)
        import re as _re


        km = _re.search(r'key\(([a-zA-Z0-9_]*)$', line_text)
        if km:
            old = km.group(1)
            if old:
                start = self.editor.index(f'insert-{len(old)}c')
                self.editor.delete(start, 'insert')
            self.editor.insert('insert', item)
            self._close_suggest()
            self.update_line_numbers()
            self._highlight_code()
            return 'break'

        m = _re.search(r'([a-zA-Z0-9_/]*)$', line_text)
        old = m.group(1) if m else ''
        if old:
            start = self.editor.index(f'insert-{len(old)}c')
            self.editor.delete(start, 'insert')


        self.editor.insert('insert', item)
        self._close_suggest()
        self.update_line_numbers()
        self._highlight_code()
        return 'break'

    def _on_arrow_up(self, event=None):
        if self._suggest and self._suggest.winfo_ismapped():
            cur = self._suggest_list.curselection()
            cur = cur[0] if cur else 0
            if cur > 0:
                self._suggest_list.selection_clear(0, 'end')
                self._suggest_list.selection_set(cur - 1)
                self._suggest_list.activate(cur - 1)
            return 'break'
        return None

    def _on_arrow_down(self, event=None):
        if self._suggest and self._suggest.winfo_ismapped():
            cur = self._suggest_list.curselection()
            cur = cur[0] if cur else 0
            if cur < self._suggest_list.size() - 1:
                self._suggest_list.selection_clear(0, 'end')
                self._suggest_list.selection_set(cur + 1)
                self._suggest_list.activate(cur + 1)
            return 'break'
        return None

    def _on_enter(self, event=None):

        if self._suggest and self._suggest.winfo_ismapped():
            return self._accept_suggest(event)
        return None

    def update_line_numbers(self, event=None):

        lines = self.editor.get('1.0', 'end-1c').count('\n') + 1
        self.line_numbers.configure(state='normal')
        self.line_numbers.delete('1.0', 'end')
        for i in range(1, lines + 1):
            self.line_numbers.insert('end', f'{i}\n')
        self.line_numbers.configure(state='disabled')
        self.line_numbers.yview_moveto(self.editor.yview()[0])
        self.status_bar.configure(text=f'NUD v{NUD_VERSION}  |  行数: {lines}')

    def show_welcome(self, autorun=True):



        self.editor.delete('1.0', 'end')
        self.editor.insert('1.0', DEFAULT_CODE)
        self.update_line_numbers()
        self._highlight_code()
        if autorun:
            self.run_code()

    def show_changelog(self):

        win = tk.Toplevel(self.root)
        win.title(f'NUD v{NUD_VERSION} 更新日志')
        win.configure(bg='#1e1e1e')
        win.geometry('620x300')
        win.transient(self.root)
        win.grab_set()

        title_lbl = tk.Label(win, text='📜 更新日志', bg='#1e1e1e', fg='#569cd6',
                             font=('Consolas', 13, 'bold'))
        title_lbl.pack(pady=(14, 8))

        text = tk.Text(win, bg='#252526', fg='#d4d4d4', relief='flat',
                       font=('Consolas', 11), padx=12, pady=8)
        text.pack(fill='both', expand=True, padx=14, pady=(0, 14))
        text.configure(state='normal')
        text.insert('end', '版本      日期      更新内容\n')
        text.insert('end', '-' * 58 + '\n')
        for line in CHANGELOG:
            text.insert('end', line + '\n')
        text.configure(state='disabled')

        win.lift()
        win.after(10, win.focus_force)


    def _refresh_project(self):

        tree = self.project_tree

        for item in tree.get_children():
            tree.delete(item)
        root_dir = self.project_root
        if not root_dir or not os.path.isdir(root_dir):
            self.project_tree.insert('', 'end', text='(未选择项目文件夹)')
            return
        self._scan_dir(root_dir, '')

    def _scan_dir(self, path, parent):

        try:
            entries = sorted(os.listdir(path), key=str.lower)
        except OSError:
            return
        dirs, files = [], []
        for name in entries:
            full = os.path.join(path, name)
            if os.path.isdir(full) and not name.startswith('.'):
                if name in ('__pycache__', '打包输出', 'build', 'dist'):
                    continue
                dirs.append(name)
            elif os.path.isfile(full) and name.lower().endswith('.und'):
                files.append(name)
        for d in dirs:
            node_id = self.project_tree.insert(parent, 'end', text=f'📁 {d}', open=False)
            self._scan_dir(os.path.join(path, d), node_id)

        pinned, normal = [], []
        for f in files:
            full = os.path.join(path, f)
            rel = os.path.relpath(full, self.project_root)
            (pinned if rel in self._pinned else normal).append(f)
        for f in pinned:
            self.project_tree.insert(parent, 'end', text=f'📌 {f}', values=(os.path.join(path, f),))
        for f in normal:
            self.project_tree.insert(parent, 'end', text=f'📄 {f}', values=(os.path.join(path, f),))

    def _on_project_open(self, event):

        pass

    def _on_project_dblclick(self, event):

        item = self.project_tree.identify('item', event.x, event.y)
        if not item:
            return
        values = self.project_tree.item(item, 'values')
        if not values:
            return
        path = values[0]
        self._load_und(path)

    def _on_project_rightclick(self, event):

        item = self.project_tree.identify('item', event.x, event.y)
        if not item:
            return
        values = self.project_tree.item(item, 'values')
        if not values:
            return
        self.project_tree.selection_set(item)
        self._ctx_item = item
        self._ctx_path = values[0]

        menu = tk.Menu(self.root, tearoff=0, bg='#252526', fg='#d4d4d4',
                       activebackground='#094771', activeforeground='white')
        rel = os.path.relpath(self._ctx_path, self.project_root)
        menu.add_command(label='✏️ 重命名', command=self._rename_file)
        menu.add_command(label='🗑️ 删除', command=self._delete_file)
        if rel in self._pinned:
            menu.add_command(label='📌 取消置顶', command=self._unpin_file)
        else:
            menu.add_command(label='📌 置顶', command=self._pin_file)
        menu.tk_popup(event.x_root, event.y_root)
        menu.grab_release()

    def _rename_file(self):

        if not self._ctx_path:
            return
        old_path = self._ctx_path
        old_name = os.path.basename(old_path)
        new_name = simpledialog.askstring(
            '重命名', f'请输入新文件名（{old_name}）',
            initialvalue=old_name, parent=self.root)
        if not new_name or new_name == old_name:
            return
        new_name = new_name.strip()
        if not new_name.lower().endswith('.und'):
            new_name += '.und'
        new_path = os.path.join(os.path.dirname(old_path), new_name)
        if os.path.exists(new_path):
            messagebox.showerror('重命名失败', f'已存在同名文件: {new_name}')
            return
        try:
            os.rename(old_path, new_path)

            if self.current_file == old_path:
                self.current_file = new_path
                self.file_label.configure(text=new_name)

            old_rel = os.path.relpath(old_path, self.project_root)
            new_rel = os.path.relpath(new_path, self.project_root)
            if old_rel in self._pinned:
                self._pinned.discard(old_rel)
                self._pinned.add(new_rel)
                self._save_pinned()
            self._refresh_project()
            self._log(f'✏️ 已重命名: {old_name} → {new_name}', 'info')
        except Exception as e:
            messagebox.showerror('重命名失败', f'{e}')

    def _delete_file(self):

        if not self._ctx_path:
            return
        name = os.path.basename(self._ctx_path)
        ok = messagebox.askyesno('删除确认',
                                 f'确定要删除「{name}」吗？\n\n文件会送入回收站，可恢复。',
                                 parent=self.root)
        if not ok:
            return
        try:
            self._send_to_trash(self._ctx_path)

            rel = os.path.relpath(self._ctx_path, self.project_root)
            if rel in self._pinned:
                self._pinned.discard(rel)
                self._save_pinned()
            if self.current_file == self._ctx_path:
                self.current_file = None
                self.file_label.configure(text='未命名.und')
            self._refresh_project()
            self._log(f'🗑️ 已删除: {name}', 'info')
        except Exception as e:
            messagebox.showerror('删除失败', f'{e}')

    @staticmethod
    def _send_to_trash(path):

        try:
            import winshell
            winshell.delete_file(path, no_confirm=True, silent=True)
            return
        except Exception:
            pass
        try:
            import ctypes
            from ctypes import wintypes
            class SHFILEOPSTRUCTW(ctypes.Structure):
                _fields_ = [
                    ('hwnd', wintypes.HWND), ('wFunc', ctypes.c_uint),
                    ('pFrom', wintypes.LPCWSTR), ('pTo', wintypes.LPCWSTR),
                    ('fFlags', ctypes.c_uint16), ('fAnyOperationsAborted', wintypes.BOOL),
                    ('hNameMappings', ctypes.c_void_p), ('lpszProgressTitle', wintypes.LPCWSTR),
                ]
            FO_DELETE = 3
            FOF_ALLOWUNDO = 0x40
            src = path + '\0'
            op = SHFILEOPSTRUCTW(0, FO_DELETE, src, None, FOF_ALLOWUNDO, False, None, None)
            ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
            return
        except Exception:
            os.remove(path)

    def _pin_file(self):

        if not self._ctx_path:
            return
        rel = os.path.relpath(self._ctx_path, self.project_root)
        self._pinned.add(rel)
        self._save_pinned()
        self._refresh_project()
        self._log(f'📌 已置顶: {os.path.basename(self._ctx_path)}', 'info')

    def _unpin_file(self):

        if not self._ctx_path:
            return
        rel = os.path.relpath(self._ctx_path, self.project_root)
        self._pinned.discard(rel)
        self._save_pinned()
        self._refresh_project()
        self._log(f'📌 已取消置顶: {os.path.basename(self._ctx_path)}', 'info')

    def _pinned_path(self):

        return os.path.join(os.path.dirname(os.path.abspath(__file__)), '.nud_pinned.txt')

    def _load_pinned(self):

        try:
            with open(self._pinned_path(), 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self._pinned.add(line)
        except (OSError, IOError):
            pass

    def _get_initial_buttons(self, source):


        try:
            from nud_core import parse, BUTTON, BUTTON_DEFAULTS
            ast, _ = parse(source)
            if ast is None:
                return []
            buttons = []
            def walk(nodes):
                if not nodes:
                    return
                for n in nodes:
                    if n.type == BUTTON:
                        buttons.append({
                            'name': n.name, 'text': getattr(n, 'text', n.name),
                            'x': n.x, 'y': n.y,
                            'color': getattr(n, 'color', BUTTON_DEFAULTS['color']),
                            'hidden': False, 'clickable': True,
                            'body': getattr(n, 'body', None),
                            'text_kind': getattr(n, 'text_kind', 'literal') or 'literal',
                            'image': getattr(n, 'image', None),
                        })
                    walk(getattr(n, 'body', []) or [])
                    walk(getattr(n, 'else_body', []) or [])
            walk(ast)
            return buttons
        except Exception:
            return []

    def _save_pinned(self):

        try:
            with open(self._pinned_path(), 'w', encoding='utf-8') as f:
                for rel in sorted(self._pinned):
                    f.write(rel + '\n')
        except (OSError, IOError):
            pass

    def _choose_project_dir(self):

        path = filedialog.askdirectory(title='选择项目文件夹')
        if not path:
            return
        self.project_root = path
        self._refresh_project()

    def _load_und(self, path):

        if not os.path.exists(path):
            self._log(f'文件不存在: {path}', 'info')
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.editor.delete('1.0', 'end')
            self.editor.insert('1.0', content)
            self.current_file = path
            self.file_label.configure(text=os.path.basename(path))
            self.update_line_numbers()
            self._highlight_code()
        except Exception as e:
            messagebox.showerror('无法打开文件', f'{e}')

    def open_file(self):

        path = filedialog.askopenfilename(
            title='打开 .und 文件',
            filetypes=[('NUD 程序', '*.und'), ('所有文件', '*.*')]
        )
        if not path:
            return
        self._load_und(path)

    def save_file(self):

        if self.current_file:
            path = self.current_file
        else:
            path = filedialog.asksaveasfilename(
                title='保存 .und 文件',
                defaultextension='.und',
                filetypes=[('NUD 程序', '*.und'), ('所有文件', '*.*')]
            )
        if not path:
            return
        try:
            content = self.editor.get('1.0', 'end-1c')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            self.current_file = path
            self.file_label.configure(text=os.path.basename(path))
        except Exception as e:
            messagebox.showerror('无法保存文件', f'{e}')

    def run_code(self):

        if self._running:
            self._log('⚠️ 程序还在运行中，请稍候', 'info')
            return

        source = self.editor.get('1.0', 'end-1c')


        self.output.configure(state='normal')
        self.output.delete('1.0', 'end')
        self.output.configure(state='disabled')


        self.stage.delete('all')
        self._bot_widgets.clear()



        init_buttons = self._get_initial_buttons(source)
        if init_buttons:
            self._buttons = init_buttons
            self.render_bots(init_buttons)

        self._running = True
        self._log('⏳ 运行中...', 'info')
        self.root.update_idletasks()




        def worker():
            try:
                extra_env = {
                    '_input_cb': self._ask_input,
                    '_key_start_cb': self._start_key_listen,
                    '_key_stop_cb': self._stop_key_listen,
                    '_key_press_cb': self._on_key_press,
                    '_key_read_cb': self._read_key_buf,
                    '_print_cb': self._live_output,
                    '_music_cb': self._play_music,
                }
                result = run_nud(source, extra_env=extra_env)
            except Exception as e:
                result = ([], [(-1, f'运行时错误: {e}')], [], {}, [], [])

            self.root.after(0, self._finish_run, *result)

        import threading
        threading.Thread(target=worker, daemon=True).start()


    def _ask_input(self, prompt):

        import queue
        q = queue.Queue()
        def _do():
            from tkinter import simpledialog
            val = simpledialog.askstring('NUD 输入', prompt, parent=self.root)
            q.put(val if val is not None else '')
        try:
            self.root.after(0, _do)
            return q.get(timeout=600)
        except Exception:
            return ''


    def _start_key_listen(self):

        self._key_buf = ''
        self._key_listening = True
        try:
            self.root.bind_all('<KeyPress>', self._on_key_press, add=True)
        except Exception:
            pass

    def _stop_key_listen(self):

        self._key_listening = False
        try:
            self.root.unbind_all('<KeyPress>')
        except Exception:
            pass

    def _read_key_buf(self):

        buf = self._key_buf
        self._key_buf = ''
        return buf

    def _play_music(self, action, data):



        try:
            import ctypes
            winmm = ctypes.windll.winmm

            def mci(cmd):
                try:
                    winmm.mciSendStringW(cmd, None, 0, None)
                except Exception:
                    pass
            if action == 'play':
                fname = data.get('file', '')
                if not fname:
                    return

                cand = [os.path.join(os.path.dirname(self.current_file or ''), fname),
                        os.path.join(os.path.dirname(os.path.abspath(__file__)), fname),
                        fname]
                path = None
                for c in cand:
                    if c and os.path.exists(c):
                        path = c
                        break
                if path is None:
                    self._log(f'🔊 找不到音乐文件: {fname}（放在 .und 同目录或 NUD 目录）', 'error')
                    return
                mci('close nud_mus')
                mci(f'open "{path}" alias nud_mus')
                mci('play nud_mus')
            elif action == 'volume':
                v = int(data.get('value', 100))
                v = max(0, min(100, v))
                mci(f'setaudio nud_mus volume to {v * 10}')
            elif action == 'speed':
                s = float(data.get('value', 1))
                if s <= 0:
                    return
                mci(f'set nud_mus speed to {int(s * 1000)}')
            elif action == 'die':
                mci('pause nud_mus')
        except Exception:
            pass

    def _live_output(self, text, color=None):

        try:
            self.root.after(0, self._append_output, text, color)
        except Exception:
            pass

    def _append_output(self, text, color=None):

        try:
            self.output.configure(state='normal')
            tag = f'c{color}' if color else None
            if tag:
                self.output.insert('end', text + '\n', tag)
            else:
                self.output.insert('end', text + '\n')
            self.output.configure(state='disabled')
            self.output.see('end')
        except Exception:
            pass

    def _on_key_press(self, event=None):

        if not self._key_listening:
            return
        if event is None:
            return
        ch = getattr(event, 'char', '')
        if ch and ch.isprintable():
            self._key_buf += ch
        else:
            ks = getattr(event, 'keysym', '') or ''
            if ks and ks not in ('Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R', 'Caps_Lock'):
                self._key_buf += f'[{ks}]'

    def _finish_run(self, output, errors, buttons, env, moves, popups=None):

        self._running = False
        self._buttons = buttons
        self._env = env

        if self._key_listening:
            self._stop_key_listen()




        self.output.configure(state='normal')
        if errors:
            for ln, msg in errors:
                prefix = f'[第 {ln} 行] ' if ln and ln > 0 else ''
                self.output.insert('end', f'{prefix}{msg}\n', 'error')
            self._log('❌ 运行出错', 'error')
        else:
            self.output.insert('end', '\n✓ 程序运行完毕\n', 'success')
            self._log('✅ 运行成功', 'success')

        self.output.configure(state='disabled')
        self.output.see('end')


        self.render_bots(buttons)


        if popups:
            self._show_popups(popups)


        smooth_moves = []
        for move_cmd in moves:
            name = move_cmd.get('name')
            new_x = move_cmd.get('x', 0)
            new_y = move_cmd.get('y', 0)
            if move_cmd.get('smooth'):
                smooth_moves.append(move_cmd)
                continue

            if name in self._bot_widgets:
                for b in buttons:
                    if b['name'] == name:
                        b['x'] = new_x
                        b['y'] = new_y
                        break
                self.render_bots(buttons)
        if smooth_moves:
            self._run_smooth_moves(smooth_moves)

    def _show_popups(self, popups):

        open_wins = []

        def open_popup(p):
            win = tk.Toplevel(self.root)
            win.title(p.get('title') or 'NUD 弹窗')
            h = p.get('height') or 300
            w = p.get('width') or 240
            win.geometry(f'{h}x{w}')
            win.transient(self.root)
            frame = tk.Frame(win, bg='#1e1e1e', padx=16, pady=14)
            frame.pack(fill='both', expand=True)

            for line in p.get('lines', []):
                style = 'second' if line['kind'] == 'txt2' else 'main'
                fg = '#9ca3af' if style == 'second' else '#e2e8f0'
                tk.Label(frame, text=line['text'], bg='#1e1e1e', fg=fg,
                         font=('Microsoft YaHei', style == 'main' and 14 or 12),
                         justify='left', anchor='w').pack(fill='x', pady=3)


            if p.get('toggle'):
                state_var = tk.StringVar(value=p['toggle']['hide'])
                lbl = tk.Label(frame, textvariable=state_var, bg='#1e1e1e', fg='#fbbf24', font=('Microsoft YaHei', 12))
                lbl.pack(pady=6)
                state_idx = {'show': False}

                def toggle_state():
                    state_idx['show'] = not state_idx['show']
                    togg = p['toggle']
                    state_var.set(togg['show'] if state_idx['show'] else togg['hide'])

                tk.Button(frame, text='切换', command=toggle_state,
                          bg='#374151', fg='#fff', relief='flat').pack(pady=4)


            btns = p.get('buttons') or [{'text': '确定', 'click': None}]
            bframe = tk.Frame(frame, bg='#1e1e1e')
            bframe.pack(side='bottom', pady=10)
            for b in btns:
                def on_click(b=b):
                    if b.get('click'):
                        tk.messagebox.showinfo('NUD', b['click'], parent=self.root)
                tk.Button(bframe, text=b['text'], command=on_click,
                          bg='#10b981', fg='#fff', relief='flat', padx=14, pady=4,
                          font=('Microsoft YaHei', 11)).pack(side='left', padx=6)


            win.protocol('WM_DELETE_WINDOW', win.destroy)
            win.focus_set()
            open_wins.append(win)

        def die_popup():

            if open_wins:
                w = open_wins.pop()
                try:
                    w.destroy()
                except tk.TclError:
                    pass

        for ev in popups:
            if isinstance(ev, dict) and ev.get('action') == 'die':
                die_popup()
            else:

                p = ev.get('spec') if isinstance(ev, dict) and 'spec' in ev else ev
                open_popup(p)

    def clear_output(self):

        self.output.configure(state='normal')
        self.output.delete('1.0', 'end')
        self.output.configure(state='disabled')

    def _draw_stage_grid(self):

        self.stage.delete('grid')
        w = self.stage.winfo_width()
        h = self.stage.winfo_height()
        if w < 10 or h < 10:
            return
        cx, cy = w // 2, h // 2

        self.stage.create_line(cx, 0, cx, h, fill='#2a2a40', tags='grid')
        self.stage.create_line(0, cy, w, cy, fill='#2a2a40', tags='grid')

    @staticmethod
    def _load_button_image(path, base_dir):






        full_path = os.path.join(base_dir, path) if not os.path.isabs(path) else path
        if not os.path.exists(full_path):
            return None, f'文件不存在: {full_path}'


        try:
            from PIL import Image, ImageTk
            img = Image.open(full_path)
            img = img.convert('RGBA') if img.mode not in ('RGBA', 'RGB', 'L') else img
            img = img.resize((48, 48), Image.LANCZOS)
            return ImageTk.PhotoImage(img), None
        except ImportError:
            pil_missing = True
        except Exception as e:
            return None, f'PIL 解码失败 ({type(e).__name__}: {e})'


        try:
            return tk.PhotoImage(file=full_path).subsample(2, 2), None
        except Exception as e:
            ext = os.path.splitext(path)[1].lower()
            if pil_missing:
                hint = 'Pillow 未安装，只支持 png/gif。运行 pip install Pillow 可支持全部格式'
            else:
                hint = f'不支持 {ext or "该"} 格式'
            return None, f'{hint} ({type(e).__name__}: {e})'

    @staticmethod
    def _color_code_to_hex(code):

        mapping = {
            30: '#3a3a3a', 31: '#d84040', 32: '#0e7a30', 33: '#c9a227',
            34: '#2a5db0', 35: '#8e44ad', 36: '#1f8a8a', 37: '#5a5a5a',
        }
        return mapping.get(code, '#0e7a30')

    @staticmethod
    def _brighten(hex_color, factor=0.25):

        try:
            hex_color = hex_color.lstrip('#')
            r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
            r = min(255, int(r + (255 - r) * factor))
            g = min(255, int(g + (255 - g) * factor))
            b = min(255, int(b + (255 - b) * factor))
            return f'#{r:02x}{g:02x}{b:02x}'
        except Exception:
            return hex_color

    def render_bots(self, bots):


        for widget in self._bot_widgets.values():
            widget.destroy()
        self._bot_widgets.clear()

        w = self.stage.winfo_width()
        h = self.stage.winfo_height()
        if w < 10 or h < 10:
            return

        cx, cy = w // 2, h // 2

        for bot in bots:
            name = bot.get('name', '')
            if bot.get('hidden'):
                continue


            px = cx + bot.get('x', 0) * (w / 480)
            py = cy - bot.get('y', 0) * (h / 360)

            text = bot.get('text', name)
            text_kind = bot.get('text_kind', 'literal')
            color_code = bot.get('color', 32)
            bg_color = self._color_code_to_hex(color_code)


            if text_kind == 'var':
                var_name = text
                text = str(self._env.get(var_name, var_name))


            image_path = bot.get('image')
            img = None
            if image_path:
                img, img_err = self._load_button_image(image_path, os.path.dirname(self.current_file or ''))
                if img_err:
                    self._log(f'[按钮 {name}] 贴图加载失败，已回退为纯文字: {image_path}\n  原因: {img_err}', 'info')


            clickable = bot.get('clickable', True)


            if self._env.get('botlight'):
                active_bg = self._brighten(bg_color, 0.25)
            else:
                active_bg = bg_color
            btn = tk.Button(
                self.stage, text=text, bg=bg_color, fg='white',
                font=('Consolas', 9, 'bold'), relief='flat',
                cursor='hand2' if clickable else 'arrow', compound='left',
                state='normal' if clickable else 'disabled',
                activebackground=active_bg, activeforeground='white',
            )
            if img:
                btn.configure(image=img)
                btn.image = img


            if clickable:
                btn.configure(command=lambda n=name, x=bot.get('x', 0), y=bot.get('y', 0):
                              self.on_bot_click(n, x, y))


            self.stage.create_window(px, py, window=btn, anchor='center', tags='bot')
            self._bot_widgets[name] = btn

    def _log(self, text, tag=None):

        self.output.configure(state='normal')
        if tag:
            self.output.insert('end', text + '\n', tag)
        else:
            self.output.insert('end', text + '\n')
        self.output.configure(state='disabled')
        self.output.see('end')

    def on_bot_click(self, name, x, y):

        if self._running:
            return

        body = None
        for b in self._buttons:
            if b.get('name') == name:
                body = b.get('body')
                break

        if not body:
            self._log(f'[bot {name}] 没有事件块', 'info')
            return

        self._running = True



        def worker():
            new_output = []
            moves = []
            errors = run_handler(body, self._env, new_output, [], self._buttons, moves=moves)
            self.root.after(0, self._finish_click, new_output, errors, moves)

        import threading
        threading.Thread(target=worker, daemon=True).start()

    def _finish_click(self, new_output, errors, moves):

        self._running = False


        self.output.configure(state='normal')
        if errors:
            for ln, msg in errors:
                prefix = f'[第 {ln} 行] ' if ln and ln > 0 else ''
                self.output.insert('end', f'{prefix}{msg}\n', 'error')
        self.output.configure(state='disabled')
        self.output.see('end')


        if moves:
            self._run_smooth_moves(moves)
        else:

            self.render_bots(self._buttons)
            self._check_touch()

    def _run_smooth_moves(self, moves, index=0):

        if index >= len(moves):

            self.render_bots(self._buttons)
            self._check_touch()
            return
        move_cmd = moves[index]
        m_name = move_cmd.get('name')
        new_x = move_cmd.get('x', 0)
        new_y = move_cmd.get('y', 0)
        duration = move_cmd.get('duration')


        if duration and duration > 0:
            steps = max(2, int(duration * 50))
            interval = 20
        else:
            steps, interval = 15, 20
        self._animate_move(
            m_name, new_x, new_y, steps, interval,
            lambda: self._run_smooth_moves(moves, index + 1),
        )

    def _animate_move(self, name, target_x, target_y, steps=15, interval=20, callback=None):

        btn_data = None
        for b in self._buttons:
            if b['name'] == name:
                btn_data = b
                break
        if btn_data is None:
            if callback:
                self.root.after(interval, callback)
            return

        start_x, start_y = btn_data.get('x', 0), btn_data.get('y', 0)
        if start_x == target_x and start_y == target_y:
            if callback:
                self.root.after(interval, callback)
            return

        frame = [0]

        def tick():
            frame[0] += 1
            t = frame[0] / steps
            if t >= 1:
                btn_data['x'], btn_data['y'] = target_x, target_y
                self.render_bots(self._buttons)
                self._check_touch()
                if callback:
                    callback()
            else:
                btn_data['x'] = start_x + (target_x - start_x) * t
                btn_data['y'] = start_y + (target_y - start_y) * t
                self.render_bots(self._buttons)
                self._check_touch()
                self.root.after(interval, tick)

        tick()

    def _check_touch(self):

        targets = [b for b in self._buttons if b.get('touch')]
        if not targets:
            return
        for mover in self._buttons:
            if mover.get('hidden'):
                continue
            mx, my = mover.get('x', 0), mover.get('y', 0)
            for tgt in targets:
                if tgt.get('hidden') or tgt is mover:
                    continue
                tx, ty = tgt.get('x', 0), tgt.get('y', 0)
                if (mx - tx) ** 2 + (my - ty) ** 2 <= 50 ** 2:

                    self._run_touch(tgt)
                    return

    def _run_touch(self, tgt):

        body = tgt.get('touch') or []
        if not body:
            return
        if self._running:
            return

        def worker():
            try:
                err = run_handler(body, self._env, [], self._buttons, self._buttons)
                if err:
                    self.root.after(0, lambda: self._log(f'触碰事件错误: {err}', 'err'))
            except Exception as e:
                self.root.after(0, lambda: self._log(f'触碰事件错误: {e}', 'err'))

        import threading
        threading.Thread(target=worker, daemon=True).start()

    def run(self):

        self.root.mainloop()


if __name__ == '__main__':
    app = NUDEditor()
    app.run()
