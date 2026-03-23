import asyncio
import json
import logging
import random
import urllib.parse
from enum import Enum
from io import StringIO
from pathlib import Path
from typing import Awaitable, Callable, List

import aiofiles
import aiohttp
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TableNames(Enum):
    ALL_PRODUCTS = "AllProducts"
    PUBMED = "PubMed"
    ORTHOLOGS = "Orthologs"
    INTERPRODOMAINS = "InterPro"
    COMMUNITY = "CommunityExpComments"
    NOTES_ANNOTATIONS = "Notes"
    USER_COMMENTS = "UserComments"

    def __str__(self) -> str:
        return self.value

    @classmethod
    def list(cls) -> List[str]:
        return [c.value for c in cls]


def get_configuration(project: str) -> str:
    """Map DB name to correct URL prefix."""
    project = project.lower()
    if project in ["plasmodb", "toxodb", "amoebadb"]:
        return project.replace("db", "")
    if project == "microsporidiadb":
        return "micro"
    if project == "piroplasmadb":
        return "piro"
    return project


async def _get_text_with_retries(
    session: aiohttp.ClientSession,
    url: str,
    retries: int = 3,
    backoff_base: float = 0.5,
) -> str | None:
    """Fetch text from URL with retries on transient errors."""
    for attempt in range(retries):
        try:
            async with session.get(url) as resp:
                resp.raise_for_status()
                return await resp.text()
        except aiohttp.ClientResponseError as e:
            if e.status in (429, 500, 502, 503, 504) and attempt < retries - 1:
                delay = backoff_base * (2**attempt) + random.random() * 0.2
                logger.warning(f"Retrying {url} after {e.status}, wait {delay:.2f}s")
                await asyncio.sleep(delay)
                continue
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            if attempt < retries - 1:
                delay = backoff_base * (2**attempt) + random.random() * 0.2
                logger.warning(f"Retrying {url} after {e}, wait {delay:.2f}s")
                await asyncio.sleep(delay)
                continue
            raise
    return None


async def _url_exists_with_retries(
    session: aiohttp.ClientSession,
    url: str,
    retries: int = 3,
    backoff_base: float = 0.5,
) -> bool:
    """
    Check if a URL exists using async requests with retries.
    Works for binary files like .gz without trying to decode.
    """
    for attempt in range(retries):
        try:
            async with session.head(url, allow_redirects=True) as resp:
                if resp.status == 200:
                    return True
                else:
                    return False
        except (
            aiohttp.ClientResponseError,
            aiohttp.ClientError,
            asyncio.TimeoutError,
        ) as e:
            if attempt < retries - 1:
                delay = backoff_base * (2**attempt) + random.random() * 0.2
                logger.warning(f"Retrying {url} after {e}, wait {delay:.2f}s")
                await asyncio.sleep(delay)
                continue
            logger.warning(f"URL check failed for {url}: {e}")
            return False
    return False


# Then replace your url_checker with:
async def url_checker(session: aiohttp.ClientSession, url: str) -> bool:
    return await _url_exists_with_retries(session, url)


async def fetch_data_for_gene_table(
    session: aiohttp.ClientSession,
    gene_id: str,
    db_prefix: str,
    table_name: str = TableNames.ALL_PRODUCTS.value,
) -> pd.DataFrame | None:
    """Fetch data for a specific gene from VEuPathDB API.

    Args:
        session: An aiohttp ClientSession object.
        gene_id: The gene identifier.
        db_prefix: The database prefix (e.g., "ToxoDB").
        table_name: The name of the table to fetch (default is "AllProducts").
    Returns:
        A pandas DataFrame with the fetched data, or None if no data is found.
    """
    if table_name not in TableNames.list():
        raise ValueError(f"Invalid table name: {table_name}")

    path_prefix = get_configuration(db_prefix)
    report_config = {"tables": [table_name], "includeHeader": True}
    rc_enc = urllib.parse.quote(json.dumps(report_config, separators=(",", ":")), safe="")
    primary = urllib.parse.quote(f"{gene_id},{db_prefix}", safe="")

    url = (
        f"https://{db_prefix.lower()}.org/{path_prefix.lower()}"
        "/service/record-types/gene/"
        "searches/single_record_question_GeneRecordClasses_GeneRecordClass/"
        f"reports/tableTabular?primaryKeys={primary}&reportConfig={rc_enc}"
    )

    text = await _get_text_with_retries(session, url)
    if not text:
        return None

    try:
        # Some responses are JSON error objects
        test_json = json.loads(text)
        if isinstance(test_json, dict) and not test_json.get("isValid", True):
            logger.warning(f"No data for gene {gene_id}")
            return None
    except json.JSONDecodeError:
        pass

    df = pd.read_csv(StringIO(text), sep="\t", dtype=str)
    df.columns = df.columns.str.strip()
    return df


async def fetch_data_for_organism_table(
    session: aiohttp.ClientSession,
    org: str,
    db_prefix: str,
    table_name: str = TableNames.ALL_PRODUCTS.value,
) -> pd.DataFrame | None:
    """Fetch data for a specific organism from VEuPathDB API.

    Args:
        session: An aiohttp ClientSession object.
        org: The organism name.
        db_prefix: The database prefix (e.g., "ToxoDB").
        table_name: The name of the table to fetch (default is "AllProducts").
    Returns:
        A pandas DataFrame with the fetched data, or None if no data is found.
    """
    if table_name not in TableNames.list():
        raise ValueError(f"Invalid table name: {table_name}")

    path_prefix = get_configuration(db_prefix)
    report_config = {"tables": [table_name], "includeHeader": True}
    rc_enc = urllib.parse.quote(json.dumps(report_config, separators=(",", ":")), safe="")
    org_enc = urllib.parse.quote(f'["{org}"]', safe="")

    url = (
        f"https://{db_prefix.lower()}.org/{path_prefix.lower()}"
        "/service/record-types/transcript/searches/GenesByTaxon/reports/tableTabular"
        f"?organism={org_enc}&reportConfig={rc_enc}"
    )
    print(url)

    text = await _get_text_with_retries(session, url)
    if not text:
        return None

    try:
        test_json = json.loads(text)
        if isinstance(test_json, dict) and not test_json.get("isValid", True):
            logger.warning(f"No data for organism {org}")
            return None
    except json.JSONDecodeError:
        pass

    df = pd.read_csv(StringIO(text), sep="\t", dtype=str)
    df.columns = df.columns.str.strip()
    return df


async def fetch_syntenic_for_gene(
    session: aiohttp.ClientSession,
    gene_id: str,
    db_prefix: str,
) -> pd.DataFrame | None:
    """Fetch only syntenic orthologs for a gene.

    Args:
        session: An aiohttp ClientSession object.
        gene_id: The gene identifier.
        db_prefix: The database prefix (e.g., "ToxoDB").
        Returns:
        A pandas DataFrame with syntenic orthologs, or None if none found.
    """
    df = await fetch_data_for_gene_table(session, gene_id, db_prefix, TableNames.ORTHOLOGS.value)
    if df is None or df.empty:
        return None
    if "Syntenic?" not in df.columns:
        raise ValueError(f"'Syntenic?' column missing for {gene_id}")

    df_syntenic = df[df["Syntenic?"].str.lower() == "yes"]
    return df_syntenic if not df_syntenic.empty else None


async def async_fetch_runner(
    ids: List[str],
    db_prefix: str,
    table_name: str = TableNames.ALL_PRODUCTS.value,
    func: Callable[[aiohttp.ClientSession, str, str, str], Awaitable[pd.DataFrame | None]] | None = None,
    concurrency: int = 10,
    timeout_seconds: int = 30,
) -> List[pd.DataFrame]:
    """Run fetch function across many IDs with concurrency.

    Args:
        ids: List of gene IDs or organism names.
        db_prefix: The database prefix (e.g., "ToxoDB").
        table_name: The name of the table to fetch (default is "AllProducts").
        func: The async function to call for each ID (e.g., fetch_data_for_gene_table).
        concurrency: Number of concurrent requests.
        timeout_seconds: Timeout for each request in seconds.
    Returns:

        A list of pandas DataFrames with the fetched data.
    """
    if func is None:
        raise ValueError("func must be provided")

    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=concurrency)

    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
        sem = asyncio.Semaphore(concurrency)

        async def worker(identifier: str) -> pd.DataFrame | None:
            async with sem:
                try:
                    return await func(session, identifier, db_prefix, table_name)
                except Exception as e:
                    logger.error(f"Error fetching {identifier}: {e}")
                    return None

        tasks = [asyncio.create_task(worker(i)) for i in ids]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]


async def async_download_file(session: aiohttp.ClientSession, url: str, dest: Path) -> Path | None:
    """Download a single file to the destination path."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        async with session.get(url) as resp:
            resp.raise_for_status()
            async with aiofiles.open(dest, "wb") as f:
                async for chunk in resp.content.iter_chunked(1024 * 1024):  # 1 MB chunks
                    await f.write(chunk)
        logger.info(f"Downloaded {url} -> {dest}")
        return dest
    except Exception as e:
        logger.error(f"Failed to download {url}: {e}")
        return None


async def async_download_runner(
    urls: List[str], dest_folder: Path, concurrency: int = 5, timeout_seconds: int = 60
) -> List[Path]:
    """Download multiple files concurrently from URLs to a local folder."""
    timeout = aiohttp.ClientTimeout(total=timeout_seconds)
    connector = aiohttp.TCPConnector(limit=concurrency, limit_per_host=concurrency)

    async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
        sem = asyncio.Semaphore(concurrency)

        async def worker(url: str) -> Path | None:
            async with sem:
                filename = url.split("/")[-1]
                dest = dest_folder / filename
                return await async_download_file(session, url, dest)

        tasks = [asyncio.create_task(worker(u)) for u in urls]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]
