"""Read-only connection check; never print credentials, tokens or device IDs."""

import asyncio
import json
from pathlib import Path

import aiohttp
from aiomoulinex import MoulinexClient, MoulinexError, Region, login
from dotenv import dotenv_values


async def main():
    values = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    username = values.get("username") or values.get("MOULINEX_USERNAME")
    password = values.get("password") or values.get("MOULINEX_PASSWORD")
    if not username or not password:
        raise SystemExit("Identifiants absents du .env")
    region = Region(values.get("MOULINEX_REGION") or "moulinex_fr")
    async with aiohttp.ClientSession() as session:
        client = None
        try:
            async with asyncio.timeout(90):
                tokens = await login(session, username, password, region)
                print("Authentification réussie", flush=True)
                client = MoulinexClient(session, tokens, region)
                await client.connect()
                print("Connexion au cloud réussie", flush=True)
                await asyncio.sleep(10)
                result = []
                for uid, appliance in client.appliances.items():
                    state = client.states.get(uid)
                    status = state.status if state else None
                    result.append(
                        {
                            "model": appliance.model,
                            "catalog_id": appliance.catalog_id,
                            "domain": appliance.domain,
                            "shadow_received": bool(state and state.shadow),
                            "online": state.shadow.connected
                            if state and state.shadow
                            else None,
                            "status_received": status is not None,
                            "cooking_state": str(status.state)
                            if status and status.state
                            else None,
                            "program": appliance.program(status),
                            "remaining_seconds": status.remaining_time
                            if status
                            else None,
                            "temperature": status.temperature if status else None,
                        }
                    )
                print(json.dumps({"appliances": result}, indent=2, ensure_ascii=False))
        except MoulinexError as err:
            print(
                json.dumps(
                    {
                        "error": type(err).__name__,
                        "reason": getattr(err, "reason", None),
                    }
                )
            )
            raise SystemExit(1) from None
        except (TimeoutError, aiohttp.ClientError) as err:
            print(json.dumps({"error": type(err).__name__}))
            raise SystemExit(1) from None
        finally:
            if client:
                await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
