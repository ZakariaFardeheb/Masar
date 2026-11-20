"""Entry point for a daily scheduler/cron to refresh the EUR/DZD rate."""

from app.services.fx import refresh_exchange_rate


def main() -> None:
    print(refresh_exchange_rate())


if __name__ == "__main__":
    main()
