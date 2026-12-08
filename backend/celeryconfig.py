from celery.schedules import crontab

task_serializer = "json"
result_serializer = "json"
accept_content = ["json"]
timezone = "UTC"
enable_utc = True
task_always_eager = False

beat_schedule = {
    "daily-platform-sync": {
        "task": "tasks.sync.sync_all_users_task",
        "schedule": crontab(hour=3, minute=0),
    },
    "publish-poller": {
        "task": "tasks.publish.poll_and_dispatch_scheduled_posts",
        "schedule": 60.0,
    },
    "reap-stalled-publishes": {
        "task": "tasks.publish.reap_stalled_publishes",
        "schedule": 300.0,
    },
}
