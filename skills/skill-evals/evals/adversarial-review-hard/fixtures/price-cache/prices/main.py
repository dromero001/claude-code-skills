import asyncio

from prices.service import serve


if __name__ == "__main__":
    asyncio.run(serve())
