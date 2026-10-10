#!/usr/bin/env python3
"""Copy approved personal records only; preserve originals and deduplicate by SHA256."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'scripts/sources.json'

def snapshot():
    config = json.loads(CONFIG.read_text())
    records, seen, problems = [], {}, []
    for source in config['sources']:
        path = Path(source['source'])
        if not path.is_file():
            problems.append({'source': str(path), 'reason': 'missing'})
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            problems.append({'source': str(path), 'reason': type(exc).__name__})
            continue
        digest = hashlib.sha256(data).hexdigest()
        # Content-addressed paths preserve previous revisions and avoid name collisions.
        relative = seen.get(digest)
        if relative is None:
            relative = str(Path('健康/来源') / source['category'] / (digest[:16] + path.suffix.lower()))
            target = ROOT / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.read_bytes() != data:
                target.write_bytes(data)
            seen[digest] = relative
        records.append({**source, 'stored': relative, 'sha256': digest, 'bytes': len(data)})
    manifest = {'schema': 1, 'sources': records, 'uniqueFiles': len(seen), 'problems': problems}
    (ROOT / '健康/来源/清单.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    lines = ['# 来源索引', '', '原件和历史分析分层保存。历史笔记中的医嘱、推断和时间表并不自动生效。相同内容只保存一份；修改后的原件保留旧版。', '', '| 文件 | 分类 | 日期 | 本仓库副本 |', '|---|---|---|---|']
    for item in records:
        local = item['stored'].removeprefix('健康/来源/')
        lines.append(f"| {item['name'].replace('|', ' ')} | {item['category']} | {item.get('date', '见原文')} | [查看]({local}) |")
    lines += ['', f'白名单来源 {len(config["sources"])} 个；成功读取 {len(records)} 个；去重后 {len(seen)} 个文件。', '']
    if problems:
        lines += ['## 未读取来源', '', *[f"- {item['source']}：{item['reason']}" for item in problems], '']
    (ROOT / '健康/来源/README.md').write_text('\n'.join(lines))
    for item in records:
        assert hashlib.sha256((ROOT / item['stored']).read_bytes()).hexdigest() == item['sha256']
    print(json.dumps({'sources': len(records), 'uniqueFiles': len(seen), 'unreadable': len(problems)}, ensure_ascii=False))
    if problems:
        raise SystemExit(1)

if __name__ == '__main__':
    snapshot()
