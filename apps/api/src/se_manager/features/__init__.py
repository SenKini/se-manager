"""按业务能力切分的模块。

每个 feature 固定分层：domain / application / infrastructure + api.py。
跨 feature 只能通过对方包的 __init__.py 公开接口，禁止 import 内部模块。
"""
