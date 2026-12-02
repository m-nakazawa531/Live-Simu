from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from sqlalchemy.orm import relationship

# SQLAlchemyインスタンスを生成し、各モデルとDB操作を結びつける
db = SQLAlchemy()


class Memo(db.Model):
    __tablename__ = "memos"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(50), nullable=False)
    content = db.Column(db.Text)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", name="fk_memos_users"), nullable=False
    )
    user = relationship("User", back_populates="memos")


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)

    memos = relationship("Memo", back_populates="user")
    # ユーザーごとの運営ステータス（所持金・注目度・選択中会場）を1対1で保持
    live_status = relationship("LiveStatus", back_populates="user", uselist=False)
    # ユーザーが作成したライブ企画一覧（1対多）
    live_plans = relationship("LivePlan", back_populates="user")
    # ライブ開催・席運試しの実績履歴一覧（1対多）
    live_histories = relationship("LiveHistory", back_populates="user")

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class LiveStatus(db.Model):
    """ダッシュボードに表示する所持金・注目度・選択中会場をユーザーごとに保存"""

    __tablename__ = "live_statuses"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", name="fk_live_statuses_users"),
        nullable=False,
        unique=True,
    )
    # 初期資金：次のライブ企画や開催コストに使う
    money = db.Column(db.Integer, nullable=False, default=5_000_000)
    # 注目度（0〜100）：集客力や観客満足度に影響する
    hype = db.Column(db.Integer, nullable=False, default=50)
    # デフォルト選択会場（hall / arena / dome）
    selected_venue = db.Column(db.String(30), nullable=False, default="hall")

    user = relationship("User", back_populates="live_status")


class LivePlan(db.Model):
    """ライブ企画作成（アーティスト・公演名・会場・演出・価格・販売枚数）を保存"""

    __tablename__ = "live_plans"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", name="fk_live_plans_users"),
        nullable=False,
    )
    artist_name = db.Column(db.String(100), nullable=False)
    tour_title = db.Column(db.String(120), nullable=False)
    venue_key = db.Column(db.String(30), nullable=False, default="hall")
    # ステージ・演出プランキー（standard / lighting / pyrotechnics）
    stage_key = db.Column(db.String(30), nullable=False, default="standard")
    ticket_price = db.Column(db.Integer, nullable=False, default=9000)
    sales_target = db.Column(db.Integer, nullable=False, default=1200)
    # 開催済みかどうかのフラグ（開催後も企画として振り返れるようにする）
    is_held = db.Column(db.Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="live_plans")


class LiveHistory(db.Model):
    """開催結果（売上・経費・利益・満足度）と席運試し履歴を保存"""

    __tablename__ = "live_histories"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", name="fk_live_histories_users"),
        nullable=False,
    )
    venue_name = db.Column(db.String(100), nullable=False)
    action_type = db.Column(db.String(20), nullable=False)  # "ライブ開催" or "席運試し"
    show_label = db.Column(db.String(160), nullable=False, default="")
    attendees = db.Column(db.Integer, nullable=False, default=0)
    revenue = db.Column(db.Integer, nullable=False, default=0)
    cost = db.Column(db.Integer, nullable=False, default=0)
    profit = db.Column(db.Integer, nullable=False, default=0)
    satisfaction = db.Column(db.Integer, nullable=False, default=0)
    seat_grade = db.Column(db.String(80), nullable=False)
    hype_delta = db.Column(db.Integer, nullable=False, default=0)

    user = relationship("User", back_populates="live_histories")