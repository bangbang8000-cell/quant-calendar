#!/usr/bin/env python3
"""pytest for user_manager"""
import pytest


@pytest.fixture(scope='module')
def um(tmp_path_factory):
    """模块级独立 UserManager：把 SQLite/JSON 用户存储隔离到本模块临时目录。

    全量顺序红根因（CI assert False，单跑不复现）：
      1) test_checks.py 对 session 级 db.DB_FILE 调 init_db() → 共享库建表；
      2) test_alerts_api.py 把 alice 写入**共享单例** user_manager.users（只回滚
         db.DB_FILE，未回滚单例内存），alice 留在该单例里；
      3) test_audit_api.py 的 add_user 触发单例 _save_users()，把 alice 连同其它
         用户一起写回 session 共享库；
      4) 本模块新建 UserManager() 从共享库读到残留 alice → add_user('alice') 返回
         False → assert False。

    这里沿用 conftest.patch_data_dir 的既有隔离模式（临时 DATA_DIR/DB_FILE + 恢复），
    并同步重定向 user_manager.DATA_FILE（import 时绑定的 JSON 路径），使本模块的
    增/删用户只落在自己的库里，不再依赖全量执行顺序。
    """
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
    import db
    import paths
    import user_manager as um_mod

    tmp = str(tmp_path_factory.mktemp('user-manager'))
    old_db_dir, old_db_file = db.DATA_DIR, db.DB_FILE
    old_users_file = paths.USERS_FILE
    old_data_file = getattr(um_mod, 'DATA_FILE', None)

    db.DATA_DIR = tmp
    db.DB_FILE = os.path.join(tmp, 'app.db')
    paths.USERS_FILE = os.path.join(tmp, 'users.json')
    um_mod.DATA_FILE = paths.USERS_FILE  # import 时绑定，需同步改指
    db.init_db()
    try:
        yield um_mod.UserManager()
    finally:
        db.DATA_DIR, db.DB_FILE = old_db_dir, old_db_file
        paths.USERS_FILE = old_users_file
        if old_data_file is not None:
            um_mod.DATA_FILE = old_data_file


class TestUserManager:
    def test_admin_exists(self, um):
        admin = um.get_user('admin')
        assert admin is not None
        assert admin['role'] == 'admin'

    def test_guest_exists(self, um):
        guest = um.get_user('guest')
        assert guest is not None
        assert guest['role'] == 'guest'
        assert guest.get('locked') is True

    def test_password_verify(self, um):
        assert um.verify_password('admin', 'admin')
        assert um.verify_password('guest', 'guest')
        assert not um.verify_password('admin', 'wrong')

    def test_add_and_delete(self, um):
        assert um.add_user('alice', 'pw123', 'user')
        assert not um.add_user('alice', 'x')
        assert um.delete_user('alice')

    def test_admin_guest_protected(self, um):
        assert not um.delete_user('admin')
        assert not um.delete_user('guest')

    def test_guest_role_locked(self, um):
        assert not um.update_user('guest', role='admin')

    def test_list_users_no_leak(self, um):
        for u in um.list_users():
            assert 'password' not in u
