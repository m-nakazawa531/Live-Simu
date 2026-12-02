from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo

DAILY_BONUS_MONEY = 500_000
scheduler = BackgroundScheduler(timezone=ZoneInfo("Asia/Tokyo"))


def grant_noon_bonus(app, db, status_model, history_model=None):
    with app.app_context():
        statuses = status_model.query.all()
        for st in statuses:
            st.money += DAILY_BONUS_MONEY
            if history_model is not None:
                history = history_model(
                    user_id=st.user_id,
                    venue_name=st.selected_venue or "定期ボーナス",
                    action_type="定期ボーナス",
                    show_label="12:00 定期支給",
                    attendees=0,
                    revenue=DAILY_BONUS_MONEY,
                    cost=0,
                    profit=DAILY_BONUS_MONEY,
                    satisfaction=0,
                    seat_grade="",
                    hype_delta=0,
                )
                db.session.add(history)
        db.session.commit()


def init_scheduler(app, db, status_model, history_model=None):
    if scheduler.running:
        return
    scheduler.add_job(
        func=grant_noon_bonus,
        trigger=CronTrigger(hour=12, minute=0),
        args=[app, db, status_model, history_model],
        id="noon_money_bonus",
        replace_existing=True,
    )
    scheduler.start()