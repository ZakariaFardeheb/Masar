"""Run the background queue worker with ``python -m app.jobs.worker``."""

from rq import Worker

from app.jobs.queue import get_queue, get_redis


def main() -> None:
    redis = get_redis()
    Worker([get_queue()], connection=redis).work()


if __name__ == "__main__":
    main()
