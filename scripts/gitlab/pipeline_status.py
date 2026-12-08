# -*- coding: utf-8 -*-
"""查询 GitLab pipeline 状态（Web 会话，无需 private token）。

背景: 本机只有 git over HTTP 的用户名/密码，GitLab API 的 private token 没有；
`/api/v4` 走 basic auth 返回 401，pipeline badge 也需登录。
实测 `/-/pipelines.json` 接受 Web 会话 cookie，故用「登录 → 读 JSON」这条路。

用法:
  python scripts/gitlab/pipeline_status.py              # 最近 5 条
  python scripts/gitlab/pipeline_status.py --watch      # 跟踪最新一条到结束
  python scripts/gitlab/pipeline_status.py --id 337     # 指定 pipeline，列出各 job
"""
import argparse
import json
import os
import re
import sys
import time

import requests

BASE = os.environ.get('QC_GITLAB_BASE', 'http://10.202.54.53')
PROJECT = os.environ.get('QC_GITLAB_PROJECT', 'evergreen/quant-calendar')
USER = os.environ.get('QC_GITLAB_USER', 'evergreen')
PASSWORD = os.environ.get('QC_GITLAB_PASSWORD', 'mfkipkhgef')

DONE = {'success', 'failed', 'canceled', 'skipped', 'manual'}


def session():
    s = requests.Session()
    r = s.get(BASE + '/users/sign_in', timeout=20)
    m = re.search(r'name="authenticity_token" value="([^"]+)"', r.text)
    if not m:
        raise SystemExit('拿不到 CSRF token（登录页结构变了？）')
    s.post(BASE + '/users/sign_in', data={
        'authenticity_token': m.group(1),
        'user[login]': USER,
        'user[password]': PASSWORD,
    }, timeout=20)
    return s


def pipelines(s, n=5):
    d = s.get('%s/%s/-/pipelines.json' % (BASE, PROJECT), timeout=20).json()
    out = []
    for p in d.get('pipelines', [])[:n]:
        out.append({
            'id': p.get('id'),
            # details 是对象: {icon,text,label,group,...}, 取 group 作为机器可判定的状态
            # details = {status:{icon,text,label,group,...}, stages:[...]}
            'status': ((p.get('details') or {}).get('status') or {}).get('group'),
            'status_text': ((p.get('details') or {}).get('status') or {}).get('text'),
            'ref': (p.get('ref') or {}).get('name') if isinstance(p.get('ref'), dict) else p.get('ref'),
            'sha': (p.get('commit') or {}).get('short_id'),
            'title': (p.get('commit') or {}).get('title', '')[:50],
            'created_at': p.get('created_at'),
        })
    return out


def jobs(s, pid):
    d = s.get('%s/%s/-/pipelines/%s.json' % (BASE, PROJECT, pid), timeout=20).json()
    return [{'name': j.get('name'), 'status': j.get('status'),
             'duration': j.get('duration')} for j in d.get('jobs', [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--watch', action='store_true')
    ap.add_argument('--id', type=int)
    ap.add_argument('--interval', type=int, default=30)
    ap.add_argument('--timeout', type=int, default=1800)
    args = ap.parse_args()

    s = session()

    if args.id:
        print('pipeline %s jobs:' % args.id)
        for j in jobs(s, args.id):
            print('  %-28s %-10s %ss' % (j['name'], j['status'], j['duration']))
        return 0

    if not args.watch:
        for p in pipelines(s):
            print('%s %-10s %-12s %-8s %s | %s' % (
                p['id'], p['status'], p['ref'], p['sha'], p['created_at'], p['title']))
        return 0

    deadline = time.time() + args.timeout
    last = None
    while time.time() < deadline:
        cur = pipelines(s, 1)[0]
        line = '%s %-10s %s' % (cur['id'], cur['status'], cur['sha'])
        if line != last:
            print(line, flush=True)
            last = line
        if cur['status'] in DONE:
            print('\n--- jobs ---')
            for j in jobs(s, cur['id']):
                print('  %-28s %-10s %ss' % (j['name'], j['status'], j['duration']))
            return 0 if cur['status'] == 'success' else 1
        time.sleep(args.interval)
    print('超时未结束（%ds）' % args.timeout)
    return 2


if __name__ == '__main__':
    sys.exit(main())
