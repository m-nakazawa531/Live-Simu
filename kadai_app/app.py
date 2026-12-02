from flask import Flask, Response
from flask_migrate import Migrate
from flask_login import LoginManager
from models import db, User
from auth.views import auth_bp

from live_simu.views import live_simu_bp

# Flaskアプリ本体を作成
app = Flask(__name__)
# config.py の設定値（DB URI・SECRET_KEYなど）を読み込む
app.config.from_object("config.Config")

# DBとマイグレーション機能をアプリに紐づける
db.init_app(app)
migrate = Migrate(app, db)

# ログイン管理を設定（未ログイン時は auth.login へ誘導）
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_message = "認証していません：ログインしてください"
login_manager.login_view = "auth.login"

# 各機能Blueprintを一括登録
for bp in (auth_bp, live_simu_bp):
    app.register_blueprint(bp)

from flask import abort, redirect, request, url_for
from flask_login import current_user


@app.errorhandler(404)
def handle_not_found(error):
    # /static/ 配下の存在しないファイルはそのまま404にする
    if request.path.startswith("/static/"):
        abort(404)

    # ログイン済みならダッシュボードへ、未ログインならログイン画面へ飛ばす
    if current_user.is_authenticated:
        return redirect(url_for("live_simu.index"))
    return redirect(url_for("auth.login"))


# ブラウザが要求する /favicon.ico に対して空の204を返し、404リダイレクトを防ぐ
@app.route("/favicon.ico")
def favicon():
    return Response(status=204)


# セッションの user_id からログインユーザーを復元
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# 共通ルーティング・エラーハンドラを読み込み
from views import *

import os
from models import db, LiveStatus, LiveHistory
from live_simu.jikan import init_scheduler

if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
    init_scheduler(app, db, LiveStatus, LiveHistory)

if __name__ == "__main__":
    app.run(debug=True)