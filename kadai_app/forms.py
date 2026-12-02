from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    SubmitField,
    PasswordField,
    IntegerField,
    SelectField,
)
from wtforms.validators import DataRequired, Length, ValidationError, NumberRange
from models import Memo, User


class MemoForm(FlaskForm):
    title = StringField(
        "タイトル：",
        validators=[
            DataRequired("タイトルは必須入力です"),
            Length(max=10, message="10文字以下で入力してください"),
        ],
    )
    content = TextAreaField("内容：")
    submit = SubmitField("送信")

    def validate_title(self, title):
        memo = Memo.query.filter_by(title=title.data).first()
        if memo:
            raise ValidationError(
                f"タイトル '{title.data}' は既に存在します。別のタイトルを入力してください。"
            )


class LoginForm(FlaskForm):
    username = StringField(
        "ユーザー名：", validators=[DataRequired("ユーザー名は必須入力です")]
    )
    password = PasswordField(
        "パスワード: ",
        validators=[Length(4, 10, "パスワードの長さは4文字以上10文字以内です")],
    )
    submit = SubmitField("ログイン")

    def validate_password(self, password):
        if not (
            any(c.isalpha() for c in password.data)
            and any(c.isdigit() for c in password.data)
            and any(c in "!@#$%^&*()" for c in password.data)
        ):
            raise ValidationError(
                "パスワードには【英数字と記号：!@#$%^&*()】を含める必要があります"
            )


class SignUpForm(LoginForm):
    submit = SubmitField("サインアップ")

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError("そのユーザー名は既に使用されています")




class LivePlanForm(FlaskForm):
    """ライブ企画作成＆開催前シミュレーション用の入力フォーム"""

    # 1. アーティスト名・公演名
    artist_name = StringField(
        "アーティスト名：",
        validators=[
            DataRequired("アーティスト名を入力してください"),
            Length(max=100, message="100文字以下で入力してください"),
        ],
    )
    tour_title = StringField(
        "公演名：",
        validators=[
            DataRequired("公演名を入力してください"),
            Length(max=120, message="120文字以下で入力してください"),
        ],
    )
    # 2. 会場選択（第1段階：ホール・アリーナ・ドーム）
    venue = SelectField(
        "会場：",
        choices=[
            ("hall", "市民ホール（ホール）"),
            ("arena", "都市アリーナ（アリーナ）"),
            ("dome", "メガドーム（ドーム）"),
        ],
        validators=[DataRequired("会場を選択してください")],
    )
    # 3. ステージ・演出プラン
    stage = SelectField(
        "ステージ・演出：",
        choices=[
            ("standard", "シンプルステージ（基本演出）"),
            ("lighting", "LED＆ムービング照明演出"),
            ("pyrotechnics", "特効・花火＆センターステージ演出"),
        ],
        validators=[DataRequired("ステージ・演出を選択してください")],
    )
    # 4. チケット価格・販売枚数（計画枚数）
    ticket_price = IntegerField(
        "チケット価格（円）：",
        default=9500,
        validators=[
            DataRequired("チケット価格を入力してください"),
            NumberRange(min=2000, max=60000, message="2,000円〜60,000円で入力してください"),
        ],
    )
    sales_target = IntegerField(
        "販売予定枚数（枚）：",
        default=1200,
        validators=[
            DataRequired("販売予定枚数を入力してください"),
            NumberRange(min=100, max=80000, message="100枚〜80,000枚で入力してください"),
        ],
    )
    # フォームの送信ボタン（どちらが押されたかをビュー側で判別してシミュレーション or 開催を実行）
    simulate_submit = SubmitField("開催前の収支をシミュレーション")
    run_submit = SubmitField("この内容でライブを開催する")