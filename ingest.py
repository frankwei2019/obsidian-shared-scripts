"""LLM-Wiki Ingest 启动器 — 99-System/ingest.py

用法：
    python3 99-System/ingest.py <源文件路径> [--type 成语|选题|资源|笔记]
    python3 99-System/ingest.py --batch <目录路径> [--type ...]

行为（单文件）：
1. 把源文件复制到 raw/<类型>/<日期>-<原名>  （Raw 不可变）
2. 在 00-Inbox/ 生成 ingest-<日期>-<slug>.md  骨架笔记（带 frontmatter + 5 问引导）
3. 打印一段 Claude Code prompt，用户复制粘贴 → Claude 按 CLAUDE.md 完成 Ingest

行为（--batch）：
1. 递归扫描目录，匹配支持扩展名（mp4/txt/md/pdf/png/jpg）
2. 逐个按单文件流程处理
3. 末尾生成 00-Inbox/batch-<日期>-preview.md 预览表（含所有源的 raw + Inbox 路径 + 大小）
4. 用户 review 预览表后，逐个调 /ingest 完成 LLM 端 5 步

为什么不一步到位？
- 真正的 ingest 需要 NLP 推理（提炼 takeaway / 跨引用 / 调性匹配）— 这是 LLM 的活
- 这个脚本只做"原料钉死 + 启动骨架"两件事
"""
import os, sys, shutil, argparse, datetime, re, time

ROOT = os.environ.get('OBSIDIAN_ROOT') or os.getcwd()
INBOX = os.path.join(ROOT, '00-Inbox')
RAW = os.path.join(ROOT, 'raw')
SUPPORTED_EXTS = {'.mp4', '.txt', '.md', '.pdf', '.png', '.jpg', '.jpeg', '.docx'}


def slug(name):
    s = re.sub(r'[\\/:*?"<>|]', '-', name)
    s = re.sub(r'\s+', '-', s).strip('-')
    return s[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', nargs='?', default=None, help='源文件路径（mp4 / txt / md）')
    ap.add_argument('--batch', default=None, help='批处理目录：递归扫描支持扩展名的文件')
    ap.add_argument('--watch', default=None, help='监听目录：新文件出现自动生成 Inbox 骨架（Ctrl+C 停）')
    ap.add_argument('--type', default='笔记', choices=['成语', '选题', '资源', '笔记', '其他'])
    ap.add_argument('--note', default='', help='一句备注（你看到这素材时想到啥）')
    args = ap.parse_args()

    modes = [args.source, args.batch, args.watch]
    if sum(bool(m) for m in modes) != 1:
        ap.error('需要且只能指定 source / --batch / --watch 之一')

    if args.batch:
        run_batch(args.batch, args.type, args.note)
        return
    if args.watch:
        run_watch(args.watch, args.type, args.note)
        return

    src = args.source
    if not os.path.isabs(src):
        src = os.path.abspath(src)
    if not os.path.exists(src):
        print(f'❌ 源文件不存在：{src}')
        sys.exit(1)

    today = datetime.date.today().isoformat()
    base = os.path.basename(src)
    name = os.path.splitext(base)[0]
    s = slug(name)
    ext = os.path.splitext(base)[1]

    # 1. 复制到 raw/
    type_dir = os.path.join(RAW, args.type)
    os.makedirs(type_dir, exist_ok=True)
    raw_dest = os.path.join(type_dir, f'{today}-{s}{ext}')
    if not os.path.exists(raw_dest):
        shutil.copy2(src, raw_dest)
        print(f'✅ Raw 已存档：raw/{args.type}/{today}-{s}{ext}')
    else:
        print(f'♻️  Raw 已存在：raw/{args.type}/{today}-{s}{ext}')

    # 2. 生成 Inbox 笔记骨架
    os.makedirs(INBOX, exist_ok=True)
    inbox_path = os.path.join(INBOX, f'ingest-{today}-{s}.md')
    if os.path.exists(inbox_path):
        print(f'⚠️  Inbox 笔记已存在，跳过生成：{inbox_path}')
        return

    note_block = f'\n> 💭 当时想到：{args.note}\n' if args.note else ''
    content = f'''---
title: {today} {name}
type: ingest-inbox
source_type: {args.type}
source: "[[raw/{args.type}/{today}-{s}{ext}]]"
status: #待-ingest
created: {today}
related: []
---
{note_block}
# 📥 Ingest 待办 — {name}

> **来源**：`raw/{args.type}/{today}-{s}{ext}`（Raw 不可变，仅供查阅）
>
> **类型**：{args.type}

## 5 问自检（先答完，再决定怎么进 Wiki）

1. 这是什么？（1 句话）
2. 它属于 PARA 哪一层？（项目 / 领域 / 资源）
3. 它和现有哪几篇 Wiki 笔记相关？（先列 3-5 个候选项）
4. 提炼 1-3 条 takeaway 给将来的我。
5. 下一步行动是什么？（写新 Wiki / 更新现有 / 不动）

## LLM Ingest Prompt（复制粘贴）

```
请按 vault 根 CLAUDE.md 的 Ingest 流程处理这条：
- Inbox 笔记：{inbox_path}
- 源文件：raw/{args.type}/{today}-{s}{ext}
- 5 问自检答案：（贴在这里）

完成后请：
1. 写 / 更新 Wiki 实体页
2. 同步 vault 根 index.md（全库 catalog）
3. 在 vault 根 log.md 追加 ingest 条目（append-only）
4. 给所有相关 Wiki 页补互链
```
'''
    with open(inbox_path, 'w', encoding='utf-8') as fh:
        fh.write(content)
    print(f'✅ Inbox 笔记生成：{inbox_path}')
    print()
    print('--- 下一步 ---')
    print('1. 打开 Obsidian 答 5 问自检')
    print('2. 复制上面的「LLM Ingest Prompt」发给 Claude（Claude Code 或本目录 Claude Lint 命令）')
    print('3. Claude 完成 Ingest 后，这条 Inbox 笔记可以删（或留作档案）')


def run_batch(batch_dir, ftype, note):
    """批处理：递归扫描目录，逐个 ingest，末尾生成预览表。"""
    if not os.path.isabs(batch_dir):
        batch_dir = os.path.abspath(batch_dir)
    if not os.path.isdir(batch_dir):
        print(f'❌ 批处理目录不存在：{batch_dir}')
        sys.exit(1)

    today = datetime.date.today().isoformat()
    files = []
    for r, _, fs in os.walk(batch_dir):
        for f in fs:
            if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS:
                files.append(os.path.join(r, f))

    if not files:
        print(f'⚠️  目录内未找到支持的文件：{batch_dir}')
        print(f'   支持扩展名：{sorted(SUPPORTED_EXTS)}')
        return

    print(f'📦 批处理：扫描 {batch_dir}')
    print(f'   找到 {len(files)} 个支持文件\n')

    results = []
    for i, src in enumerate(files, 1):
        print(f'--- [{i}/{len(files)}] {os.path.basename(src)} ---')
        result = _process_one(src, ftype, note, today)
        if result:
            results.append(result)
        print()

    # 写预览表
    if not results:
        print('⚠️  没有成功处理任何文件')
        return

    preview_path = os.path.join(INBOX, f'batch-{today}-preview.md')
    _write_preview(preview_path, today, batch_dir, results)
    print(f'📋 预览表已生成：{preview_path}')
    print()
    print('--- 下一步 ---')
    print('1. 打开预览表 review（每行的 raw/ + Inbox/ 路径）')
    print('2. 逐个调 /ingest 完成 LLM 端 5 问 + Wiki 写入')
    print('   或：调 /ingest-batch 让 Claude 一次处理所有 Inbox')


def _process_one(src, ftype, note, today):
    """单文件 ingest 核心，返回结果 dict 或 None（已存在跳过）。"""
    base = os.path.basename(src)
    name = os.path.splitext(base)[0]
    s = slug(name)
    ext = os.path.splitext(base)[1]

    type_dir = os.path.join(RAW, ftype)
    os.makedirs(type_dir, exist_ok=True)
    raw_dest = os.path.join(type_dir, f'{today}-{s}{ext}')
    if not os.path.exists(raw_dest):
        shutil.copy2(src, raw_dest)
        print(f'  ✅ Raw：raw/{ftype}/{today}-{s}{ext}')
    else:
        print(f'  ♻️  Raw 已存在：raw/{ftype}/{today}-{s}{ext}')

    os.makedirs(INBOX, exist_ok=True)
    inbox_path = os.path.join(INBOX, f'ingest-{today}-{s}.md')
    if os.path.exists(inbox_path):
        print(f'  ⚠️  Inbox 已存在，跳过：{inbox_path}')
        return None

    note_block = f'\n> 💭 当时想到：{note}\n' if note else ''
    content = f'''---
title: {today} {name}
type: ingest-inbox
source_type: {ftype}
source: "[[raw/{ftype}/{today}-{s}{ext}]]"
status: #待-ingest
created: {today}
related: []
---
{note_block}
# 📥 Ingest 待办 — {name}

> **来源**：`raw/{ftype}/{today}-{s}{ext}`（Raw 不可变，仅供查阅）
>
> **类型**：{ftype}

## 5 问自检（先答完，再决定怎么进 Wiki）

1. 这是什么？（1 句话）
2. 它属于 PARA 哪一层？（项目 / 领域 / 资源）
3. 它和现有哪几篇 Wiki 笔记相关？（先列 3-5 个候选项）
4. 提炼 1-3 条 takeaway 给将来的我。
5. 下一步行动是什么？（写新 Wiki / 更新现有 / 不动）

## LLM Ingest Prompt（复制粘贴）

```
请按 vault 根 CLAUDE.md 的 Ingest 流程处理这条：
- Inbox 笔记：{inbox_path}
- 源文件：raw/{ftype}/{today}-{s}{ext}
- 5 问自检答案：（贴在这里）

完成后请：
1. 写 / 更新 Wiki 实体页
2. 同步 vault 根 index.md（全库 catalog）
3. 在 vault 根 log.md 追加 ingest 条目（append-only）
4. 给所有相关 Wiki 页补互链
```
'''
    with open(inbox_path, 'w', encoding='utf-8') as fh:
        fh.write(content)
    print(f'  ✅ Inbox：{inbox_path}')

    return {
        'source': src,
        'name': name,
        'ext': ext,
        'size': os.path.getsize(src),
        'raw_path': f'raw/{ftype}/{today}-{s}{ext}',
        'inbox_path': inbox_path,
    }


def _write_preview(preview_path, today, batch_dir, results):
    """生成批处理预览表 markdown。"""
    rows = []
    rows.append(f'# 📦 Batch Ingest Preview — {today}\n')
    rows.append(f'> **批处理目录**：`{batch_dir}`')
    rows.append(f'> **处理时间**：{today}')
    rows.append(f'> **成功数**：{len(results)} 个\n')
    rows.append('> **Review 完后**：')
    rows.append('> 1. 打开每行 Inbox 笔记答 5 问')
    rows.append('> 2. 调 `/ingest` 让 Claude 完成 Wiki 端 5 步')
    rows.append('> 3. 或：调 `/ingest-batch` 一次处理全部\n')
    rows.append('---\n')
    rows.append('## 预览表\n')
    rows.append('| # | 源文件 | 大小 | 类型 | Raw 路径 | Inbox 笔记 |')
    rows.append('|---|---|---|---|---|---|')
    for i, r in enumerate(results, 1):
        inbox_rel = os.path.relpath(r['inbox_path'], ROOT).replace(os.sep, '/')
        inbox_name = os.path.basename(r['inbox_path'])
        rows.append(f"| {i} | `{r['name']}{r['ext']}` | {r['size']/1024:.1f} KB | {os.path.splitext(r['ext'])[1]} | `[[{r['raw_path']}]]` | `[[{inbox_rel}|{inbox_name}]]` |")
    rows.append('\n## 下一步操作\n')
    rows.append('```bash')
    rows.append('# 单个处理')
    rows.append('# 打开 Inbox 笔记答 5 问 → /ingest')
    rows.append('')
    rows.append('# 批量处理（让 Claude 一次读完所有 Inbox）')
    rows.append('/ingest-batch')
    rows.append('```\n')
    rows.append('## 关联\n')
    rows.append('- [[CLAUDE]] §二.1 — Ingest op')
    rows.append('- [[02-Areas/AI应用/最近上下文|最近上下文]] — 完成后 append 一行')
    rows.append('- `99-System/ingest.py` — 本脚本')

    with open(preview_path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(rows))


def run_watch(watch_dir, ftype, note):
    """监听目录：新文件出现自动生成 Inbox 骨架（前台阻塞，Ctrl+C 停）。

    文件路径含 /成语/ /选题/ /资源/ /笔记/ /其他/ 子串时自动判定类型，
    否则用 --type 默认值。
    """
    try:
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
    except ImportError:
        print('❌ 缺 watchdog 依赖，请：pip install watchdog')
        sys.exit(1)

    if not os.path.isabs(watch_dir):
        watch_dir = os.path.abspath(watch_dir)
    if not os.path.isdir(watch_dir):
        print(f'❌ 监听目录不存在：{watch_dir}')
        sys.exit(1)

    today = datetime.date.today().isoformat()
    today_lock = [today]  # 用 list 持有以便 handler 内可读最新日期

    def detect_type(path):
        path_norm = path.replace('\\', '/')
        for t in ['成语', '选题', '资源', '其他', '笔记']:
            if f'/{t}/' in path_norm:
                return t
        return ftype

    class IngestHandler(FileSystemEventHandler):
        def on_created(self, event):
            if event.is_directory:
                return
            ext = os.path.splitext(event.src_path)[1].lower()
            if ext not in SUPPORTED_EXTS:
                return
            # 防「文件还在写入」假阳性：sleep + 二次校验大小
            try:
                time.sleep(0.5)
                size1 = os.path.getsize(event.src_path)
                time.sleep(1.0)
                size2 = os.path.getsize(event.src_path)
            except OSError:
                return
            if size1 != size2:
                print(f'  ⏳ 文件还在写入，跳过本次：{event.src_path}')
                return
            cur_today = datetime.date.today().isoformat()
            today_lock[0] = cur_today
            detected = detect_type(event.src_path)
            print(f'📥 [{cur_today}] 新文件 → 类型={detected}：{event.src_path}')
            _process_one(event.src_path, detected, note, cur_today)
            print()

    handler = IngestHandler()
    observer = Observer()
    observer.schedule(handler, watch_dir, recursive=True)
    observer.start()
    print(f'👀 监听中：{watch_dir}')
    print(f'   recursive / 默认类型：{ftype}（子目录含 /成语/ /选题/ 等时自动覆盖）')
    print(f'   支持扩展名：{sorted(SUPPORTED_EXTS)}')
    print(f'   停止：Ctrl+C\n')

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print('\n👋 停止监听')
    observer.join()


if __name__ == '__main__':
    main()