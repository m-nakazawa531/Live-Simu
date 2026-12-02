from flask import abort, redirect, request, url_for
from flask_login import current_user
from werkzeug.exceptions import NotFound
from app import app


# 404エラー発生時にログインページ（またはダッシュボード）へリダイレクト
@app.errorhandler(NotFound)
def show_404_page(error):
    msg = error.description
    print("エラー内容：", msg)

    # /static/ 配下の存在しないファイルはそのまま404にする
    if request.path.startswith("/static/"):
        abort(404)

    if current_user.is_authenticated:
        return redirect(url_for("live_simu.index"))
    return redirect(url_for("auth.login"))