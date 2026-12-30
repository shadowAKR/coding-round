"""Create a team, run from backend/:

    python -m scripts.add_team "Support" --code 5678
    python -m scripts.add_team --default      (the team from the settings; runs at every start)
"""
import argparse
import asyncio

from app.core.config import settings
from app.core.database import SessionFactory, engine
from app.core.exceptions import AppError
from app.services import team_service


async def main(args: argparse.Namespace) -> None:
    async with SessionFactory() as db:
        if args.default:
            team = await team_service.ensure_default_team(
                db, settings.default_team_name, settings.team_signup_code, settings.ingest_api_key)
            print(f"Team {team.name!r} is ready.")
        else:
            try:
                team, key = await team_service.add_team(db, args.name.strip(), args.code.strip())
            except AppError as error:
                raise SystemExit(error.message) from None
            print(f"Team {team.name!r} created. People join it with the code you chose.")
            print(f"Its emails need this header (shown only now): X-API-Key: {key}")
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", nargs="?")
    parser.add_argument("--code")
    parser.add_argument("--default", action="store_true")
    parsed = parser.parse_args()
    if not parsed.default and not ((parsed.name or "").strip() and (parsed.code or "").strip()):
        parser.error("give a team name and --code, or --default")
    asyncio.run(main(parsed))
