class Config(object):
    # 開発中はエラー詳細や自動リロードを有効化
    DEBUG = True
    # セッションやCSRF保護用の秘密鍵
    SECRET_KEY = "secret-key"
    # 不要な変更追跡をオフにして警告を抑制
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # SQLiteデータベースファイルの保存先
    SQLALCHEMY_DATABASE_URI = "sqlite:///memodb.sqlite"