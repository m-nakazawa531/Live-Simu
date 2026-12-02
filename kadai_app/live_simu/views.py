import random
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, LiveStatus, LivePlan, LiveHistory
from forms import LivePlanForm

live_simu_bp = Blueprint("live_simu", __name__, url_prefix="/live")

GACHA_COST = 10_000
DEFAULT_VENUE_KEY = "zepp_tokyo"

# 会場規模の定義（ホール・ライブハウス / アリーナ / ドーム / スタジアム）
VENUE_CATEGORIES = {
    "hall": "ホール・ライブハウス",
    "arena": "アリーナ",
    "dome": "ドーム",
    "stadium": "スタジアム",
}

# 全16会場の定義
VENUES = {
    # --- ホール・ライブハウス ---
    "zepp_tokyo": {
        "name": "Zepp羽田",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/Zepp-Haneda.jpg",
        "capacity": 2700,
        "base_cost": 650_000,
        "description": "ライブハウス規模の熱量とステージの近さが魅力。1階最前や2階席が人気。",
        "seats": [
            {"rank": "SS", "grade": "1階 最前柵（センター）", "weight": 6, "bonus_hype": 22, "comment": "目の前で味わう圧倒的熱量！"},
            {"rank": "S", "grade": "1階 前方エリア", "weight": 22, "bonus_hype": 12, "comment": "音の圧と一体感が最高！"},
            {"rank": "A", "grade": "1階 フロア中央〜後方", "weight": 46, "bonus_hype": 6, "comment": "会場全体と盛り上がれるポジション！"},
            {"rank": "B", "grade": "2階 座席・バルコニー", "weight": 26, "bonus_hype": 2, "comment": "見下ろす視界と落ち着きが魅力！"},
        ],
    },
    "ex_theater": {
        "name": "EXシアター",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/exシアター.jpg",
        "capacity": 1700,
        "base_cost": 500_000,
        "description": "六本木のスタイリッシュなホール＆アリーナ型空間。距離感が近く演出が映える。",
        "seats": [
            {"rank": "SS", "grade": "Aブロック", "weight": 6, "bonus_hype": 20, "comment": "シアターならではの近さで表情まで鮮明！"},
            {"rank": "S", "grade": "Bブロック", "weight": 24, "bonus_hype": 12, "comment": "ステージと照明のバランスが抜群！"},
            {"rank": "A", "grade": "Cブロック", "weight": 45, "bonus_hype": 6, "comment": "コンパクトな空間で一体感を満喫！"},
            {"rank": "B", "grade": "バルコニー席", "weight": 25, "bonus_hype": 2, "comment": "見晴らしが良くゆったり楽しめる席！"},
        ],
    },
    "kanadevia_hall": {
        "name": "カナデビアホール",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/カナデビア.jpg",
        "capacity": 3000,
        "base_cost": 750_000,
        "description": "約3,000人規模のホール空間。音響や演出をじっくり堪能しやすい会場。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ前方", "weight": 6, "bonus_hype": 22, "comment": "ステージが目の前の大当たり席！"},
            {"rank": "S", "grade": "第1バルコニー", "weight": 24, "bonus_hype": 12, "comment": "音とパフォーマンスの迫力が魅力！"},
            {"rank": "A", "grade": "第2バルコニー", "weight": 44, "bonus_hype": 6, "comment": "ホール全体の響きを楽しめる神席！"},
            {"rank": "B", "grade": "第3バルコニー", "weight": 26, "bonus_hype": 2, "comment": "落ち着いて全体を見渡せる席！"},
        ],
    },
    "orix_theater": {
        "name": "オリックス劇場",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/オリックス.jpg",
        "capacity": 2400,
        "base_cost": 580_000,
        "description": "関西の大型ホール。ゆとりある座席配置と充実した音響設備が魅力。",
        "seats": [
            {"rank": "SS", "grade": "1階 最前列", "weight": 6, "bonus_hype": 22, "comment": "最前列ならではの圧倒的近さ！"},
            {"rank": "S", "grade": "1階 前方席", "weight": 22, "bonus_hype": 12, "comment": "音響も視界も文句なしのポジション！"},
            {"rank": "A", "grade": "1階 中央〜後方席", "weight": 46, "bonus_hype": 6, "comment": "ゆったり座って演出を楽しめる神席！"},
            {"rank": "B", "grade": "2階・3階 席", "weight": 26, "bonus_hype": 2, "comment": "ホール全体のステージ構成を見渡せる席！"},
        ],
    },
    "shochikuza": {
        "name": "大阪松竹座",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/松竹.jpg",
        "capacity": 1033,
        "base_cost": 360_000,
        "description": "道頓堀の歴史ある劇場ホール。客席とステージが近く、濃密な一体感を味わえる。",
        "seats": [
            {"rank": "SS", "grade": "1階 最前列・花道横", "weight": 6, "bonus_hype": 24, "comment": "劇場ならではの至近距離と花道の迫力に大興奮！"},
            {"rank": "S", "grade": "1階 前方席", "weight": 24, "bonus_hype": 13, "comment": "表情までしっかり見える極上の視界！"},
            {"rank": "A", "grade": "2階 前方・中央席", "weight": 44, "bonus_hype": 6, "comment": "劇場全体の華やかな空気感を見下ろせる神席！"},
            {"rank": "B", "grade": "3階 席", "weight": 26, "bonus_hype": 2, "comment": "天井の装飾やステージ全体を見渡せる席！"},
        ],
    },
    "ycc_hall": {
        "name": "YCC県民文化ホール",
        "category": "hall",
        "category_label": "ホール・ライブハウス",
        "image": "images/YCC.jpg",
        "capacity": 1989,
        "base_cost": 480_000,
        "description": "山梨を代表する大ホール。開放感のある客席で地方ツアーの熱気が広がる。",
        "seats": [
            {"rank": "SS", "grade": "1階 最前列", "weight": 6, "bonus_hype": 22, "comment": "地方公演ならではの近さと熱量にテンション最高潮！"},
            {"rank": "S", "grade": "1階 前方席", "weight": 22, "bonus_hype": 12, "comment": "ステージ全体とメンバーの視線を同時に楽しめる神席！"},
            {"rank": "A", "grade": "1階 中央〜後方席", "weight": 46, "bonus_hype": 6, "comment": "音響のバランスが良く、ペンライトの海を味わえる席！"},
            {"rank": "B", "grade": "2階 席", "weight": 26, "bonus_hype": 2, "comment": "大ホールの広がりとフォーメーションを綺麗に見渡せる席！"},
        ],
    },
    # --- アリーナ ---
    "ariake_arena": {
        "name": "有明アリーナ",
        "category": "arena",
        "category_label": "アリーナ",
        "image": "images/有明.jpg",
        "capacity": 15000,
        "base_cost": 3_200_000,
        "description": "最新設備を備えた大型アリーナ。アリーナ席やスタンドの開放感が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 4, "bonus_hype": 30, "comment": "ステージ・花道が目の前の超神席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 22, "bonus_hype": 15, "comment": "大型アリーナならではの熱気に包まれる席！"},
            {"rank": "A", "grade": "スタンド 2階席", "weight": 44, "bonus_hype": 8, "comment": "演出全体とペンライトの景色が綺麗！"},
            {"rank": "B", "grade": "スタンド 3階席", "weight": 30, "bonus_hype": 2, "comment": "会場全体のスケール感を味わえる席！"},
        ],
    },
    "osaka_jo_hall": {
        "name": "大阪城ホール",
        "category": "arena",
        "category_label": "アリーナ",
        "image": "images/大阪城.jpg",
        "capacity": 16000,
        "base_cost": 3_500_000,
        "description": "関西を代表する巨大アリーナ。熱狂的な声援と大きなスケール感が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 4, "bonus_hype": 32, "comment": "城ホールの熱気を最前線で体感！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 22, "bonus_hype": 15, "comment": "一体感と迫力満点のエリア！"},
            {"rank": "A", "grade": "スタンド 下層席", "weight": 44, "bonus_hype": 8, "comment": "視界が開けていてステージを見渡しやすい席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 30, "bonus_hype": 2, "comment": "1万人超の光の波を見下ろせる席！"},
        ],
    },
    "ecopa_arena": {
        "name": "エコパアリーナ",
        "category": "arena",
        "category_label": "アリーナ",
        "image": "images/エコパ.jpg",
        "capacity": 10000,
        "base_cost": 2_200_000,
        "description": "静岡の大型アリーナ。遠征気分と一体感のあるステージ空間が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 5, "bonus_hype": 28, "comment": "遠征の疲れも吹き飛ぶ超神席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 23, "bonus_hype": 14, "comment": "ステージとの距離感が心地よい席！"},
            {"rank": "A", "grade": "スタンド 下層席", "weight": 44, "bonus_hype": 7, "comment": "演出や全体が見やすい席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 28, "bonus_hype": 2, "comment": "アリーナ全体を見渡せるポジション！"},
        ],
    },
    "saitama_super_arena": {
        "name": "さいたまスーパーアリーナ",
        "category": "arena",
        "category_label": "アリーナ",
        "image": "images/さいたま.jpg",
        "capacity": 15000,
        "base_cost": 3_400_000,
        "description": "大型イベントの聖地クラス。特効や花道を使った大規模演出が映える。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 4, "bonus_hype": 32, "comment": "さいたまの熱狂を最前線で体感する超神席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 22, "bonus_hype": 15, "comment": "大歓声と一体感を味わえるエリア！"},
            {"rank": "A", "grade": "200レベル（スタンド下層）", "weight": 44, "bonus_hype": 8, "comment": "視界が開けていて演出全体を見やすい席！"},
            {"rank": "B", "grade": "400・500レベル（スタンド上層）", "weight": 30, "bonus_hype": 2, "comment": "巨大アリーナの光の海を見渡せる席！"},
        ],
    },
    "yokohama_arena": {
        "name": "横浜アリーナ",
        "category": "arena",
        "category_label": "アリーナ",
        "image": "images/横アリ.jpg",
        "capacity": 15000,
        "base_cost": 3_300_000,
        "description": "歴史と実績のある大型アリーナ。センターステージやアリーナ席の盛り上がりは格別。",
        "seats": [
            {"rank": "SS", "grade": "センター 最前ブロック", "weight": 4, "bonus_hype": 31, "comment": "横アリ最前線の熱気を直撃で味わう神席！"},
            {"rank": "S", "grade": "センター 後方ブロック", "weight": 22, "bonus_hype": 15, "comment": "一体感とライブ感たっぷりのエリア！"},
            {"rank": "A", "grade": "アリーナ席", "weight": 44, "bonus_hype": 8, "comment": "ステージと観客席の一体感を楽しめる席！"},
            {"rank": "B", "grade": "スタンド席", "weight": 30, "bonus_hype": 2, "comment": "会場全体を見渡せるポジション！"},
        ],
    },
    "gaishi_hall": {
        "name": "日本ガイシアリーナ",
        "category": "arena",
        "category_label": "アリーナ",
        "capacity": 10000,
        "base_cost": 4500000,
        "image": "images/ガイシ.jpg",
        "description": "約1万人収容の円形アリーナ。一体感あるライブとダイナミックな演出が楽しめる会場。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 4, "bonus_hype": 32, "comment": "ガイシの熱気を最前線で体感！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 22, "bonus_hype": 15, "comment": "一体感と迫力満点のエリア！"},
            {"rank": "A", "grade": "スタンド 下層席", "weight": 44, "bonus_hype": 8, "comment": "視界が開けていてステージを見渡しやすい席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 30, "bonus_hype": 2, "comment": "1万人超の光の波を見下ろせる席！"},
        ],
    },
    # --- ドーム ---
    "kyocera_dome": {
        "name": "京セラドーム",
        "category": "dome",
        "category_label": "ドーム",
        "image": "images/京セラ.jpg",
        "capacity": 55000,
        "base_cost": 11_000_000,
        "description": "5万人超を収容する超巨大ドーム。特効や巨大演出が映える夢の舞台。",
        "seats": [
            {"rank": "SS", "grade": "エキサイト／アリーナ最前", "weight": 3, "bonus_hype": 35, "comment": "ドーム頂点の熱狂を最前線で味わう伝説の席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "大歓声と特効に包まれる特別エリア！"},
            {"rank": "A", "grade": "2階スタンド（1塁・3塁・内野）", "weight": 47, "bonus_hype": 8, "comment": "巨大ビジョンとステージ演出を満喫できる席！"},
            {"rank": "B", "grade": "3階スタンド（ビスタ・天井席）", "weight": 30, "bonus_hype": 2, "comment": "5万人規模の光の海を見渡せるドームならではの席！"},
        ],
    },
    "tokyo_dome": {
        "name": "東京ドーム",
        "category": "dome",
        "category_label": "ドーム",
        "image": "images/東ド.jpg",
        "capacity": 55000,
        "base_cost": 11_000_000,
        "description": "5万人超の超巨大ドーム。巨大ビジョン・特効・トロッコ演出が映える夢の舞台。",
        "seats": [
            {"rank": "SS", "grade": "エキサイト／アリーナ最前", "weight": 3, "bonus_hype": 35, "comment": "東京ドーム頂点の熱狂を最前線で体感する伝説の席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "大歓声と特効に包まれる特別エリア！"},
            {"rank": "A", "grade": "2階スタンド（1塁・3塁・内野）", "weight": 47, "bonus_hype": 8, "comment": "巨大モニターとステージ演出を満喫できる席！"},
            {"rank": "B", "grade": "3階スタンド・バルコニー席", "weight": 30, "bonus_hype": 2, "comment": "5万人規模の光の海を見渡せるドームならではの席！"},
        ],
    },
    "paypay_dome": {
        "name": "PayPayドーム",
        "category": "dome",
        "category_label": "ドーム",
        "image": "images/paypay.jpg",
        "capacity": 50000,
        "base_cost": 10_200_000,
        "description": "福岡を代表する大型ドーム。巨大ステージや特効演出と遠征の盛り上がりを楽しめる舞台。",
        "seats": [
            {"rank": "SS", "grade": "エキサイト／アリーナ最前", "weight": 3, "bonus_hype": 34, "comment": "ドーム最前線で味わう圧倒的なわくわく感！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "大歓声と演出の迫力を体感できるエリア！"},
            {"rank": "A", "grade": "1塁・3塁 スタンド下層", "weight": 47, "bonus_hype": 8, "comment": "ステージ全体と巨大モニターが見やすい神席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 30, "bonus_hype": 2, "comment": "ドーム全体の光の景色を見渡せる席！"},
        ],
    },
    "vantelin_dome_nagoya": {
        "name": "バンテリンドーム ナゴヤ",
        "category": "dome",
        "category_label": "ドーム",
        "image": "images/なごや.jpg",
        "capacity": 48000,
        "base_cost": 9_800_000,
        "description": "東海エリアを代表する巨大ドーム。大規模ツアーや特効演出で圧倒的な存在感を放つ。",
        "seats": [
            {"rank": "SS", "grade": "エキサイト／アリーナ最前", "weight": 3, "bonus_hype": 34, "comment": "ナゴヤの熱狂を最前線で味わう伝説の席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "大歓声と演出の臨場感が魅力のエリア！"},
            {"rank": "A", "grade": "1塁・3塁 スタンド下層", "weight": 47, "bonus_hype": 8, "comment": "ステージと巨大モニターが見やすい神席！"},
            {"rank": "B", "grade": "3階スタンド・ビスタ席", "weight": 30, "bonus_hype": 2, "comment": "万単位のペンライトの海を見下ろせる席！"},
        ],
    },
    "premist_dome": {
        "name": "大和ハウス プレミストドーム",
        "category": "dome",
        "category_label": "ドーム",
        "image": "images/大和.jpg",
        "capacity": 41484,
        "base_cost": 3_200_000,
        "description": "北海道を代表する巨大ドーム。圧倒的なスケールと熱気で全国ツアーのクライマックスを彩る。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前列・花道付近", "weight": 5, "bonus_hype": 28, "comment": "巨大ドームなのにメンバーが目の前に！夢のような近さ！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "銀テープや特効の熱気まで全身で感じられる特等席！"},
            {"rank": "A", "grade": "2階スタンド 下段席", "weight": 45, "bonus_hype": 8, "comment": "ペンライトの波とステージの迫力をバランスよく楽しめる席！"},
            {"rank": "B", "grade": "3階スタンド 上段席", "weight": 30, "bonus_hype": 3, "comment": "ドーム全体の一体感と巨大演出を上から見渡せる席！"},
        ],
    },
    # --- スタジアム ---
    "nissan_stadium": {
        "name": "日産スタジアム",
        "category": "stadium",
        "category_label": "スタジアム",
        "image": "images/日産.jpg",
        "capacity": 72000,
        "base_cost": 14_500_000,
        "description": "国内最大級の巨大スタジアム。開放感ある空間と大規模な花火・特効演出が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 3, "bonus_hype": 38, "comment": "巨大スタジアムの最前線で味わう伝説の景色！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 18, "comment": "スケール感と歓声に包まれる特別エリア！"},
            {"rank": "A", "grade": "バック・サイドスタンド 下層", "weight": 47, "bonus_hype": 9, "comment": "巨大ステージと演出全体を見渡せる良席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 30, "bonus_hype": 3, "comment": "7万人規模の圧巻のパノラマを楽しめる席！"},
        ],
    },
    "ajinomoto_stadium": {
        "name": "味の素スタジアム",
        "category": "stadium",
        "category_label": "スタジアム",
        "image": "images/味の素.jpg",
        "capacity": 50000,
        "base_cost": 11_500_000,
        "description": "大型ライブの定番スタジアム。広大なフィールドと演出の一体感が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 3, "bonus_hype": 35, "comment": "スタジアムの熱狂を最前線で体感する超神席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 16, "comment": "開放感と迫力満点のエリア！"},
            {"rank": "A", "grade": "メイン・バックスタンド 下層", "weight": 47, "bonus_hype": 8, "comment": "ステージ全体と演出が見やすい神席！"},
            {"rank": "B", "grade": "スタンド 上層席", "weight": 30, "bonus_hype": 2, "comment": "広いスタジアムの景色を見渡せる席！"},
        ],
    },
    "japan_national_stadium": {
        "name": "国立競技場",
        "category": "stadium",
        "category_label": "スタジアム",
        "image": "images/国立.jpg",
        "capacity": 68000,
        "base_cost": 13_800_000,
        "description": "都心の巨大スタジアム。多層スタンドの迫力と特別なライブ体験が魅力。",
        "seats": [
            {"rank": "SS", "grade": "アリーナ 最前ブロック", "weight": 3, "bonus_hype": 37, "comment": "国立のステージを最前線で味わう特別な席！"},
            {"rank": "S", "grade": "アリーナ席", "weight": 20, "bonus_hype": 17, "comment": "大歓声とスケール感を全身で感じるエリア！"},
            {"rank": "A", "grade": "1・2階スタンド", "weight": 47, "bonus_hype": 9, "comment": "ステージと光の演出を見渡しやすく楽しめる神席！"},
            {"rank": "B", "grade": "3階スタンド 上層席", "weight": 30, "bonus_hype": 3, "comment": "都心の空と会場全体の景色を見渡せる席！"},
        ],
    },
}

# ステージ・演出プラン（メイン演出）
STAGES = {
    "standard": {
        "name": "シンプルステージ（基本演出）",
        "extra_cost": 150_000,
        "demand_bonus": 0.0,
        "satisfaction_bonus": 0,
    },
    "lighting": {
        "name": "LED＆ムービング照明演出",
        "extra_cost": 850_000,
        "demand_bonus": 0.08,
        "satisfaction_bonus": 10,
    },
    "center_runway": {
        "name": "センターステージ＆花道演出",
        "extra_cost": 1_500_000,
        "demand_bonus": 0.12,
        "satisfaction_bonus": 14,
    },
    "pyrotechnics": {
        "name": "特効・花火＆大型ビジョン演出",
        "extra_cost": 2_600_000,
        "demand_bonus": 0.16,
        "satisfaction_bonus": 20,
    },
}

# 追加ステージギミック（外周・フライング・リフターなど複数選択可能）
STAGE_GIMMICKS = {
    "outer_track": {
        "name": "外周（外周花道・トロッコ）",
        "extra_cost": 650_000,
        "demand_bonus": 0.06,
        "satisfaction_bonus": 8,
        "best_categories": ["arena", "dome", "stadium"],
        "vibe": "外周花道やトロッコで客席の近くを巡り、会場全体に熱気が広がる演出！",
    },
    "flying": {
        "name": "フライング演出",
        "extra_cost": 950_000,
        "demand_bonus": 0.07,
        "satisfaction_bonus": 11,
        "best_categories": ["arena", "dome"],
        "vibe": "空中を舞うダイナミックな演出で、登場シーンから客席が大盛り上がり！",
    },
    "lifter": {
        "name": "リフター（ステージ昇降）",
        "extra_cost": 450_000,
        "demand_bonus": 0.04,
        "satisfaction_bonus": 6,
        "best_categories": ["hall", "arena", "dome", "stadium"],
        "vibe": "サビや決めポーズに合わせて高低差をつける、ステージ映え抜群の昇降ギミック！",
    },
}


def build_gimmick_notes(venue: dict, valid_gimmicks: list[dict]) -> list[str]:
    """選んだ追加演出と会場規模に合わせた現場コメントを作る"""
    notes = []
    category = venue.get("category", "hall")
    for g in valid_gimmicks:
        if category in g.get("best_categories", []):
            notes.append(f"✨ {g['name']}：{g['vibe']}")
        elif g.get("name", "").startswith("フライング"):
            notes.append(f"💡 {g['name']}：天井高や空間の都合上、小規模〜屋外構成になりやすい演出です。")
        else:
            notes.append(f"💡 {g['name']}：コンパクトな会場でも距離感が近く、盛り上がりやすい構成です。")
    return notes


def get_grouped_venues() -> dict[str, list[tuple[str, dict]]]:
    """規模キー（hall / arena / dome / stadium）ごとに会場リストをまとめる"""
    grouped = {cat_key: [] for cat_key in VENUE_CATEGORIES}
    for key, venue in VENUES.items():
        cat = venue.get("category", "hall")
        grouped.setdefault(cat, []).append((key, venue))
    return grouped


def build_plan_form(selected_key: str) -> LivePlanForm:
    """VENUES の内容に合わせて会場セレクトの選択肢を組み立てる"""
    form = LivePlanForm(venue=selected_key)
    form.venue.choices = [
        (key, f"[{v['category_label']}] {v['name']}") for key, v in VENUES.items()
    ]
    return form


def get_or_create_status(user_id: int) -> LiveStatus:
    """ユーザーごとの運営ステータスを取得（未作成なら初期値で作成）"""
    status = LiveStatus.query.filter_by(user_id=user_id).first()
    if not status:
        status = LiveStatus(user_id=user_id, selected_venue=DEFAULT_VENUE_KEY)
        db.session.add(status)
        db.session.commit()
    return status


def resolve_venue_key(raw_key: str | None, fallback_key: str) -> str:
    """有効な会場キーに解決する"""
    if raw_key and raw_key in VENUES:
        return raw_key
    if fallback_key in VENUES:
        return fallback_key
    return DEFAULT_VENUE_KEY


def resolve_stage_key(raw_key: str | None) -> str:
    """有効なステージキーに解決する"""
    if raw_key and raw_key in STAGES:
        return raw_key
    return "standard"


def resolve_gimmick_keys(raw_keys: list[str] | None) -> list[str]:
    """有効な追加ギミックキーの一覧に解決する"""
    if not raw_keys:
        return []
    resolved = []
    for key in raw_keys:
        if key in STAGE_GIMMICKS and key not in resolved:
            resolved.append(key)
    return resolved


def calculate_simulation(
    venue_key: str,
    stage_key: str,
    ticket_price: int,
    sales_target: int,
    current_hype: int,
    gimmick_keys: list[str] | None = None,
) -> dict:
    """開催前の収支・動員・満足度を計算する"""
    venue = VENUES[venue_key]
    stage = STAGES[stage_key]
    valid_gimmick_keys = resolve_gimmick_keys(gimmick_keys)
    valid_gimmicks = [STAGE_GIMMICKS[k] for k in valid_gimmick_keys]

    gimmick_cost = sum(g["extra_cost"] for g in valid_gimmicks)
    gimmick_demand = sum(g["demand_bonus"] for g in valid_gimmicks)
    gimmick_satisfaction = sum(g["satisfaction_bonus"] for g in valid_gimmicks)

    planned_tickets = min(max(sales_target, 1), venue["capacity"])
    price_factor = max(0.45, min(1.15, 10_000 / max(ticket_price, 1000)))
    fill_rate = max(
        0.20,
        min(
            1.0,
            (current_hype / 100) * 0.70
            + (price_factor - 0.5) * 0.35
            + stage["demand_bonus"]
            + gimmick_demand,
        ),
    )
    estimated_attendees = int(planned_tickets * fill_rate)

    estimated_revenue = estimated_attendees * ticket_price
    estimated_cost = venue["base_cost"] + stage["extra_cost"] + gimmick_cost
    estimated_profit = estimated_revenue - estimated_cost

    price_fairness = 10 if ticket_price <= 15_000 else (-8 if ticket_price >= 30_000 else 0)
    estimated_satisfaction = max(
        10,
        min(
            100,
            int(
                45
                + (current_hype * 0.35)
                + stage["satisfaction_bonus"]
                + gimmick_satisfaction
                + price_fairness
            ),
        ),
    )

    return {
        "venue": venue,
        "stage": stage,
        "gimmicks": valid_gimmicks,
        "gimmick_keys": valid_gimmick_keys,
        "gimmick_cost": gimmick_cost,
        "gimmick_notes": build_gimmick_notes(venue, valid_gimmicks),
        "planned_tickets": planned_tickets,
        "fill_rate_pct": int(fill_rate * 100),
        "estimated_attendees": estimated_attendees,
        "estimated_revenue": estimated_revenue,
        "estimated_cost": estimated_cost,
        "estimated_profit": estimated_profit,
        "estimated_satisfaction": estimated_satisfaction,
    }


def draw_seat(venue_key: str) -> dict:
    """会場ごとの重み（weight）をもとに座席を1つ抽選"""
    seats = VENUES[venue_key]["seats"]
    weights = [s["weight"] for s in seats]
    return random.choices(seats, weights=weights, k=1)[0]


def format_seat_detail(seat: dict, venue: dict) -> str:
    """全会場の grade 表記に一致するエリア・列・番号を作る"""
    venue_name = venue.get("name", "")
    rank = seat.get("rank", "A")
    grade = seat.get("grade", "一般席")

    # --- ホール規模（hall） ---
    if venue_name == "Zepp羽田":
        if "2階" in grade or "バルコニー" in grade or rank == "B":
            area = random.choice(["2階 座席中央", "2階 バルコニー上手", "2階 バルコニー下手"])
            row = random.randint(1, 6)
            number = random.randint(1, 24)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["1階 最前柵センター", "1階 最前柵上手", "1階 最前柵下手"])
            row = 1
            number = random.randint(1, 20)
        elif "前方" in grade or rank == "S":
            area = random.choice(["1階 前方中央", "1階 前方上手", "1階 前方下手"])
            row = random.randint(2, 6)
            number = random.randint(1, 26)
        else:
            area = random.choice(["1階 フロア中央", "1階 フロア後方上手", "1階 フロア後方下手"])
            row = random.randint(7, 18)
            number = random.randint(1, 30)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "EXシアター":
        if "バルコニー" in grade or rank == "B":
            area = random.choice(["バルコニー中央", "バルコニー上手", "バルコニー下手"])
            row = random.randint(1, 5)
            number = random.randint(1, 20)
        elif "Aブロック" in grade or rank == "SS":
            area = random.choice(["Aブロック 中央", "Aブロック 上手", "Aブロック 下手"])
            row = random.randint(1, 6)
            number = random.randint(1, 20)
        elif "Bブロック" in grade or rank == "S":
            area = random.choice(["Bブロック 中央", "Bブロック 上手", "Bブロック 下手"])
            row = random.randint(7, 14)
            number = random.randint(1, 24)
        else:
            area = random.choice(["Cブロック 中央", "Cブロック 上手", "Cブロック 下手"])
            row = random.randint(15, 22)
            number = random.randint(1, 26)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "カナデビアホール":
        if "第3バルコニー" in grade or rank == "B":
            area = random.choice(["第3バルコニー中央", "第3バルコニー上手", "第3バルコニー下手"])
            row = random.randint(1, 8)
            number = random.randint(1, 24)
        elif "第2バルコニー" in grade or rank == "A":
            area = random.choice(["第2バルコニー中央", "第2バルコニー上手", "第2バルコニー下手"])
            row = random.randint(1, 9)
            number = random.randint(1, 28)
        elif "第1バルコニー" in grade or rank == "S":
            area = random.choice(["第1バルコニー中央", "第1バルコニー上手", "第1バルコニー下手"])
            row = random.randint(1, 7)
            number = random.randint(1, 26)
        else:
            area = random.choice(["アリーナ前方 中央", "アリーナ前方 上手", "アリーナ前方 下手"])
            row = random.randint(1, 8)
            number = random.randint(1, 24)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "オリックス劇場":
        if "2階・3階" in grade or rank == "B":
            area = random.choice(["2階 中央", "2階 上手・下手", "3階 中央", "3階 上手・下手"])
            row = random.randint(1, 10)
            number = random.randint(1, 30)
        elif "最前列" in grade or rank == "SS":
            area = random.choice(["1階 中央", "1階 上手", "1階 下手"])
            row = 1
            number = random.randint(1, 26)
        elif "前方" in grade or rank == "S":
            area = random.choice(["1階 前方中央", "1階 前方上手", "1階 前方下手"])
            row = random.randint(2, 8)
            number = random.randint(1, 32)
        else:
            area = random.choice(["1階 中央", "1階 後方中央", "1階 後方上手・下手"])
            row = random.randint(9, 24)
            number = random.randint(1, 36)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "大阪松竹座":
        if "3階" in grade or rank == "B":
            area = random.choice(["3階 中央", "3階 上手", "3階 下手"])
            row = random.randint(1, 7)
            number = random.randint(1, 26)
        elif "2階" in grade or rank == "A":
            area = random.choice(["2階 前方", "2階 中央", "2階 上手・下手"])
            row = random.randint(1, 8)
            number = random.randint(1, 28)
        elif "最前列" in grade or rank == "SS":
            area = random.choice(["1階 最前列センター", "1階 花道横"])
            row = 1
            number = random.randint(1, 20)
        else:
            area = random.choice(["1階 前方中央", "1階 前方上手", "1階 前方下手"])
            row = random.randint(2, 7)
            number = random.randint(1, 26)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "YCC県民文化ホール":
        if "2階" in grade or rank == "B":
            area = random.choice(["2階 中央", "2階 上手", "2階 下手"])
            row = random.randint(1, 10)
            number = random.randint(1, 30)
        elif "最前列" in grade or rank == "SS":
            area = random.choice(["1階 中央", "1階 上手", "1階 下手"])
            row = 1
            number = random.randint(1, 26)
        elif "前方" in grade or rank == "S":
            area = random.choice(["1階 前方中央", "1階 前方上手", "1階 前方下手"])
            row = random.randint(2, 8)
            number = random.randint(1, 32)
        else:
            area = random.choice(["1階 中央", "1階 後方中央", "1階 後方上手・下手"])
            row = random.randint(9, 22)
            number = random.randint(1, 34)
        return f"{grade}（{area} {row}列 {number}番）"

    # --- アリーナ規模（arena） ---
    if venue_name == "有明アリーナ":
        if "3階" in grade or rank == "B":
            area = random.choice(["3階スタンド 正面", "3階スタンド 北", "3階スタンド 南", "3階スタンド 東", "3階スタンド 西"])
            row = random.randint(1, 14)
            number = random.randint(1, 40)
        elif "2階" in grade or rank == "A":
            area = random.choice(["2階スタンドA", "2階スタンドB", "2階スタンドC", "2階スタンドD"])
            row = random.randint(1, 20)
            number = random.randint(1, 36)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナA1", "アリーナA2", "アリーナA3", "アリーナA4", "センステ最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 20)
        else:
            area = random.choice([
                "アリーナB1", "アリーナB2", "アリーナB3", "アリーナB4",
                "アリーナC1", "アリーナC2", "アリーナC3", "アリーナC4",
                "アリーナD1", "アリーナD2", "アリーナD3", "アリーナD4",
            ])
            row = random.randint(4, 18)
            number = random.randint(1, 28)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "大阪城ホール":
        if "上層" in grade or rank == "B":
            area = random.choice(["スタンド上層 北", "スタンド上層 南", "スタンド上層 東", "スタンド上層 西"])
            row = random.randint(12, 22)
            number = random.randint(1, 45)
        elif "下層" in grade or rank == "A":
            area = random.choice(["スタンド下層 A〜C", "スタンド下層 D〜G", "スタンド下層 H〜K", "スタンド下層 L〜N"])
            row = random.randint(1, 11)
            number = random.randint(1, 40)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前 Aブロック", "アリーナ最前 Bブロック", "センステ最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 20)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 20)
            number = random.randint(1, 32)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "エコパアリーナ":
        if "上層" in grade or rank == "B":
            area = random.choice(["スタンド上層 東", "スタンド上層 西", "スタンド上層 北", "スタンド上層 南"])
            row = random.randint(10, 18)
            number = random.randint(1, 40)
        elif "下層" in grade or rank == "A":
            area = random.choice(["スタンド下層 東", "スタンド下層 西", "スタンド下層 北", "スタンド下層 南"])
            row = random.randint(1, 9)
            number = random.randint(1, 36)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前 Aブロック", "アリーナ最前 Bブロック", "花道横ブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 18)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック"])
            row = random.randint(4, 16)
            number = random.randint(1, 28)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "さいたまスーパーアリーナ":
        if "400・500レベル" in grade or "上層" in grade or rank == "B":
            area = random.choice(["400レベル Aゲート側", "400レベル Bゲート側", "500レベル 上層スタンド"])
            row = random.randint(1, 16)
            number = random.randint(1, 50)
        elif "200レベル" in grade or "下層" in grade or rank == "A":
            area = random.choice(["200レベル Aゲート側", "200レベル Bゲート側", "200レベル Nゲート側", "200レベル Wゲート側"])
            row = random.randint(1, 22)
            number = random.randint(1, 45)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前 Aブロック", "アリーナ最前 Bブロック", "センステ最前ブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 22)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 22)
            number = random.randint(1, 34)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "横浜アリーナ":
        if "スタンド" in grade or rank == "B":
            area = random.choice(["スタンド 正面", "スタンド 北", "スタンド 南", "スタンド 東・西"])
            row = random.randint(1, 14)
            number = random.randint(1, 42)
        elif "アリーナ" in grade or rank == "A":
            area = random.choice(["アリーナ A", "アリーナ B", "アリーナ C", "アリーナ D", "アリーナ E", "アリーナ F"])
            row = random.randint(1, 16)
            number = random.randint(1, 36)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["センター1ブロック", "センター2ブロック", "センター3ブロック", "センステ最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 20)
        else:
            area = random.choice([
                "センター4ブロック", "センター5ブロック", "センター6ブロック",
                "センター7ブロック", "センター8ブロック", "センター9ブロック",
                "センター10ブロック", "センター11ブロック", "センター12ブロック",
            ])
            row = random.randint(1, 6)
            number = random.randint(1, 24)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "日本ガイシアリーナ":
        if "上層" in grade or rank == "B":
            area = random.choice(["スタンド上層 北", "スタンド上層 南", "スタンド上層 東", "スタンド上層 西"])
            row = random.randint(10, 18)
            number = random.randint(1, 40)
        elif "下層" in grade or rank == "A":
            area = random.choice(["スタンド下層 北", "スタンド下層 南", "スタンド下層 東", "スタンド下層 西"])
            row = random.randint(1, 9)
            number = random.randint(1, 36)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前 Aブロック", "アリーナ最前 Bブロック", "円形センステ最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 18)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック"])
            row = random.randint(4, 16)
            number = random.randint(1, 28)
        return f"{grade}（{area} {row}列 {number}番）"

    # --- ドーム規模（dome） ---
    if venue_name == "京セラドーム":
        if "3階" in grade or "ビスタ" in grade or rank == "B":
            area = random.choice(["3階スタンド 1塁側上段", "3階スタンド 3塁側上段", "3階スタンド 中央上段", "ビスタルーム"])
            row = random.randint(1, 20)
            number = random.randint(1, 160)
        elif "2階" in grade or rank == "A":
            area = random.choice(["2階スタンド 1塁側下段", "2階スタンド 3塁側下段", "2階スタンド 内野下段"])
            row = random.randint(1, 24)
            number = random.randint(1, 180)
        elif "エキサイト" in grade or "最前" in grade or rank == "SS":
            area = random.choice(["エキサイトシート 1塁側", "エキサイトシート 3塁側", "アリーナ最前 SSブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 24)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック", "アリーナ Eブロック"])
            row = random.randint(4, 25)
            number = random.randint(1, 40)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "東京ドーム":
        if "3階" in grade or "バルコニー" in grade or rank == "B":
            area = random.choice(["3階スタンド 1塁側上段", "3階スタンド 3塁側上段", "バルコニー席 1塁側", "バルコニー席 3塁側"])
            row = random.randint(1, 20)
            number = random.randint(1, 160)
        elif "2階" in grade or rank == "A":
            area = random.choice(["2階スタンド 1塁側下段", "2階スタンド 3塁側下段", "2階スタンド 内野下段"])
            row = random.randint(1, 24)
            number = random.randint(1, 180)
        elif "エキサイト" in grade or "最前" in grade or rank == "SS":
            area = random.choice(["エキサイトシート 1塁側", "エキサイトシート 3塁側", "アリーナ最前 SSブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 24)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック", "アリーナ Eブロック"])
            row = random.randint(4, 25)
            number = random.randint(1, 40)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "PayPayドーム":
        if "上層" in grade or rank == "B":
            area = random.choice(["スタンド上層 1塁側", "スタンド上層 3塁側", "スタンド上層 中央"])
            row = random.randint(16, 32)
            number = random.randint(1, 160)
        elif "下層" in grade or rank == "A":
            area = random.choice(["1塁側 スタンド下層", "3塁側 スタンド下層", "コカ・コーラシート後方スタンド"])
            row = random.randint(1, 15)
            number = random.randint(1, 180)
        elif "エキサイト" in grade or "最前" in grade or rank == "SS":
            area = random.choice(["エキサイト最前ブロック", "アリーナ最前 SSブロック", "花道サイド最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 24)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 24)
            number = random.randint(1, 40)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "バンテリンドーム ナゴヤ":
        if "3階" in grade or "ビスタ" in grade or rank == "B":
            area = random.choice(["3階スタンド 1塁側", "3階スタンド 3塁側", "プライム・ツイン", "ビスタ席"])
            row = random.randint(1, 20)
            number = random.randint(1, 160)
        elif "下層" in grade or rank == "A":
            area = random.choice(["1塁側 スタンド下層", "3塁側 スタンド下層", "内野スタンド下層"])
            row = random.randint(1, 22)
            number = random.randint(1, 180)
        elif "エキサイト" in grade or "最前" in grade or rank == "SS":
            area = random.choice(["エキサイト最前ブロック", "アリーナ最前 SSブロック", "花道サイド最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 24)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 24)
            number = random.randint(1, 40)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "大和ハウス プレミストドーム":
        if "3階" in grade or "上段" in grade or rank == "B":
            area = random.choice(["3階スタンド 北ゲート側上段", "3階スタンド 南ゲート側上段", "3階スタンド 中央上段"])
            row = random.randint(15, 28)
            number = random.randint(1, 150)
        elif "2階" in grade or "下段" in grade or rank == "A":
            area = random.choice(["2階スタンド 北ゲート側下段", "2階スタンド 南ゲート側下段", "2階スタンド 中央下段"])
            row = random.randint(1, 14)
            number = random.randint(1, 170)
        elif "最前列" in grade or "花道" in grade or rank == "SS":
            area = random.choice(["アリーナ最前 Aブロック", "アリーナ最前 Bブロック", "花道横 SSブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 22)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 22)
            number = random.randint(1, 38)
        return f"{grade}（{area} {row}列 {number}番）"

    # --- スタジアム規模（stadium） ---
    if venue_name == "日産スタジアム":
        if "上層" in grade or rank == "B":
            area = random.choice(["2階スタンド 東ゲート側", "2階スタンド 西ゲート側", "2階スタンド 北サイド"])
            row = random.randint(1, 24)
            number = random.randint(1, 180)
        elif "下層" in grade or rank == "A":
            area = random.choice(["1階バックスタンド下層", "1階サイドスタンド下層", "1階メインスタンド下層"])
            row = random.randint(1, 26)
            number = random.randint(1, 200)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前中央", "アリーナ SSブロック", "センステ最前ブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 25)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 28)
            number = random.randint(1, 45)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "味の素スタジアム":
        if "上層" in grade or rank == "B":
            area = random.choice(["メインスタンド上層", "バックスタンド上層", "南サイドスタンド上層"])
            row = random.randint(1, 22)
            number = random.randint(1, 170)
        elif "下層" in grade or rank == "A":
            area = random.choice(["メインスタンド下層", "バックスタンド下層", "北サイドスタンド下層"])
            row = random.randint(1, 24)
            number = random.randint(1, 190)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前中央", "アリーナ SSブロック", "花道サイド最前"])
            row = random.randint(1, 3)
            number = random.randint(1, 24)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 26)
            number = random.randint(1, 42)
        return f"{grade}（{area} {row}列 {number}番）"

    if venue_name == "国立競技場":
        if "3階" in grade or "上層" in grade or rank == "B":
            area = random.choice(["3層スタンド メイン側", "3層スタンド バック側", "3層スタンド サイド側"])
            row = random.randint(1, 24)
            number = random.randint(1, 180)
        elif "1・2階" in grade or rank == "A":
            area = random.choice(["1層スタンド メイン側", "1層スタンド バック側", "2層スタンド メイン側", "2層スタンド バック側"])
            row = random.randint(1, 24)
            number = random.randint(1, 190)
        elif "最前" in grade or rank == "SS":
            area = random.choice(["アリーナ最前中央", "アリーナ SSブロック", "センステ最前ブロック"])
            row = random.randint(1, 3)
            number = random.randint(1, 25)
        else:
            area = random.choice(["アリーナ Aブロック", "アリーナ Bブロック", "アリーナ Cブロック", "アリーナ Dブロック"])
            row = random.randint(4, 28)
            number = random.randint(1, 45)
        return f"{grade}（{area} {row}列 {number}番）"

    # --- フォールバック ---
    area = random.choice(["一般エリア A", "一般エリア B"])
    row = random.randint(1, 10)
    number = random.randint(1, 20)
    return f"{grade}（{area} {row}列 {number}番）"

@live_simu_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    """ダッシュボード・ライブ企画作成・会場選択・開催前収支シミュレーション画面"""
    status = get_or_create_status(current_user.id)
    selected_key = resolve_venue_key(status.selected_venue, DEFAULT_VENUE_KEY)
    form = build_plan_form(selected_key)
    simulation = None
    selected_gimmicks = resolve_gimmick_keys(request.form.getlist("gimmicks")) if request.method == "POST" else []

    if request.method == "POST":
        if form.validate_on_submit():
            venue_key = resolve_venue_key(form.venue.data, selected_key)
            stage_key = resolve_stage_key(form.stage.data)
            status.selected_venue = venue_key
            selected_key = venue_key

            plan = LivePlan(
                user_id=current_user.id,
                artist_name=form.artist_name.data.strip(),
                tour_title=form.tour_title.data.strip(),
                venue_key=venue_key,
                stage_key=stage_key,
                ticket_price=form.ticket_price.data,
                sales_target=form.sales_target.data,
                is_held=False,
            )
            db.session.add(plan)
            db.session.commit()

            simulation = calculate_simulation(
                venue_key=venue_key,
                stage_key=stage_key,
                ticket_price=plan.ticket_price,
                sales_target=plan.sales_target,
                current_hype=status.hype,
                gimmick_keys=selected_gimmicks,
            )
            simulation["artist_name"] = plan.artist_name
            simulation["tour_title"] = plan.tour_title
            simulation["plan_id"] = plan.id

            if form.run_submit.data:
                return _execute_live(status, plan, simulation)

            flash(f"企画「{plan.artist_name} / {plan.tour_title}」を保存し、開催前収支を計算しました。")
        else:
            for field_errors in form.errors.values():
                for err in field_errors:
                    flash(err)

    if simulation is None:
        current_stage = resolve_stage_key(form.stage.data)
        current_price = form.ticket_price.data or 9500
        current_target = form.sales_target.data or 1200
        simulation = calculate_simulation(
            venue_key=selected_key,
            stage_key=current_stage,
            ticket_price=current_price,
            sales_target=current_target,
            current_hype=status.hype,
            gimmick_keys=selected_gimmicks,
        )
        simulation["artist_name"] = form.artist_name.data or "STARLIGHT GROOVE"
        simulation["tour_title"] = form.tour_title.data or "Autumn Resonance Tour"
        simulation["plan_id"] = None

    plans = (
        LivePlan.query.filter_by(user_id=current_user.id)
        .order_by(LivePlan.id.desc())
        .limit(10)
        .all()
    )
    live_histories = (
        LiveHistory.query.filter_by(user_id=current_user.id, action_type="ライブ開催")
        .order_by(LiveHistory.id.desc())
        .limit(100)
        .all()
    )
    gacha_histories = (
        LiveHistory.query.filter_by(user_id=current_user.id, action_type="席運試し")
        .order_by(LiveHistory.id.desc())
        .limit(100)
        .all()
    )

    return render_template(
    "live_simu/index.html",
    venues=VENUES,
    venue_categories=VENUE_CATEGORIES,
    grouped_venues=get_grouped_venues(),
    stage_gimmicks=STAGE_GIMMICKS,
    selected_key=selected_key,
    selected_venue=VENUES[selected_key],
    selected_gimmicks=selected_gimmicks,
    status=status,
    form=form,
    simulation=simulation,
    plans=plans,
    live_histories=live_histories,
    gacha_histories=gacha_histories,
)

@live_simu_bp.route("/gacha", methods=["GET", "POST"])
def gacha_page():
    """全会場から規模別に選んで引く「席運試し」専用ページ（ログインなし体験対応）"""
    is_logged_in = current_user.is_authenticated
    status = get_or_create_status(current_user.id) if is_logged_in else None

    default_fallback = status.selected_venue if (status and status.selected_venue) else DEFAULT_VENUE_KEY
    selected_key = resolve_venue_key(default_fallback, DEFAULT_VENUE_KEY)
    selected_category = request.args.get("category") or VENUES[selected_key]["category"]
    if selected_category not in VENUE_CATEGORIES:
        selected_category = "all"

    result = None
    drawn_seats = []

    if request.method == "POST":
        venue_key = resolve_venue_key(request.form.get("venue"), selected_key)

        if is_logged_in and status.money < GACHA_COST:
            flash(f"所持金が足りません（1回抽選は ¥{GACHA_COST:,} 必要です）。")
            return redirect(url_for("live_simu.gacha_page"))

        selected_key = venue_key
        selected_category = VENUES[venue_key]["category"]
        venue = VENUES[venue_key]

        SS_BONUS_MONEY = 1_000_000
        drawn_seat = draw_seat(venue_key)
        drawn_seats = [drawn_seat]
        hype_delta = drawn_seat["bonus_hype"] // 2
        is_ss = drawn_seat.get("rank") == "SS"
        money_delta = (SS_BONUS_MONEY if is_ss else 0) - GACHA_COST

        if is_logged_in:
            status.selected_venue = venue_key
            status.money += money_delta
            status.hype = max(0, min(100, status.hype + hype_delta))

            history = LiveHistory(
                user_id=current_user.id,
                venue_name=venue["name"],
                action_type="席運試し",
                show_label=f"席運試し[{drawn_seat['rank']}]",
                attendees=0,
                revenue=SS_BONUS_MONEY if is_ss else 0,
                cost=GACHA_COST,
                profit=money_delta,
                satisfaction=0,
                seat_grade=f"[{drawn_seat['rank']}] {drawn_seat['grade']}",
                hype_delta=hype_delta,
            )
            db.session.add(history)
            db.session.commit()

        seat_detail = format_seat_detail(drawn_seat, venue)

        result = {
            "seat_grade": f"[{drawn_seat['rank']}] {seat_detail}",
            "venue_name": venue["name"],
            "hype_delta": hype_delta,
            "money_delta": money_delta,
            "comment": drawn_seat.get("comment", ""),
            "is_ss": is_ss,
        }

    recent_gachas = (
        LiveHistory.query.filter_by(user_id=current_user.id, action_type="席運試し")
        .order_by(LiveHistory.id.desc())
        .limit(6)
        .all()
        if is_logged_in
        else []
    )

    return render_template(
        "live_simu/gacha.html",
        venues=VENUES,
        venue_categories=VENUE_CATEGORIES,
        grouped_venues=get_grouped_venues(),
        selected_category=selected_category,
        selected_key=selected_key,
        selected_venue=VENUES[selected_key],
        status=status,
        recent_gachas=recent_gachas,
        gacha_cost=GACHA_COST,
        result=result,
        drawn_seats=drawn_seats,
    )



def _execute_live(status: LiveStatus, plan: LivePlan, sim: dict):
    """企画をもとにライブを開催し、売上・経費・利益・満足度を反映"""
    if status.money < sim["estimated_cost"]:
        flash(
            f"開催資金が足りません（必要経費: ¥{sim['estimated_cost']:,} / 所持金: ¥{status.money:,}）。"
        )
        return redirect(url_for("live_simu.index"))

    seat = draw_seat(plan.venue_key)
    hype_delta = (5 if sim["estimated_profit"] >= 0 else -5) + (seat["bonus_hype"] // 4)

    status.money += sim["estimated_profit"]
    status.hype = max(0, min(100, status.hype + hype_delta))
    plan.is_held = True

    gimmick_names = [g["name"] for g in sim.get("gimmicks", [])]
    gimmick_suffix = f" [{' / '.join(gimmick_names)}]" if gimmick_names else ""

    history = LiveHistory(
        user_id=current_user.id,
        venue_name=sim["venue"]["name"],
        action_type="ライブ開催",
        show_label=f"{plan.artist_name} - {plan.tour_title}{gimmick_suffix}",
        attendees=sim["estimated_attendees"],
        revenue=sim["estimated_revenue"],
        cost=sim["estimated_cost"],
        profit=sim["estimated_profit"],
        satisfaction=sim["estimated_satisfaction"],
        seat_grade=seat["grade"],
        hype_delta=hype_delta,
    )
    db.session.add(history)
    db.session.commit()

    flash(
        f"「{plan.artist_name} / {plan.tour_title}{gimmick_suffix}」開催完了！ "
        f"売上 ¥{sim['estimated_revenue']:,} / 経費 ¥{sim['estimated_cost']:,} / "
        f"利益 ¥{sim['estimated_profit']:+,} / 満足度 {sim['estimated_satisfaction']}%"
    )
    return redirect(url_for("live_simu.index"))


@live_simu_bp.route("/select/<venue_key>", methods=["POST"])
@login_required
def select_venue(venue_key):
    """選択中の会場をDBに保存する"""
    status = get_or_create_status(current_user.id)
    if venue_key in VENUES:
        status.selected_venue = venue_key
        db.session.commit()
    return redirect(url_for("live_simu.index"))