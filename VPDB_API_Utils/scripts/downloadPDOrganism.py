import asyncio
from pathlib import Path

import aiohttp
import polars as pl
import typer

from VPDB_API_Utils.API_Utils.apiFetcher import fetch_data_for_organism_table

app = typer.Typer()


async def async_main(
    organism_name: str,
    output_file: str,
) -> None:

    # get the current file_pathway
    data_path = Path(__file__).parent.parent / "data" / "organisms_full_082025.csv"

    df = pl.read_csv(data_path, separator="\t")

    if organism_name not in df["Organism"].to_list():
        print(f"Organism '{organism_name}' not found in the dataset.")
        return

    db_prefix = df.filter(pl.col("Organism") == organism_name).select("VEuPathDB Project").to_series()[0]

    async with aiohttp.ClientSession() as session:
        df_pandas = await fetch_data_for_organism_table(session=session, org=organism_name, db_prefix=db_prefix)
        if df_pandas is None:
            print(f"No data found for organism '{organism_name}'.")
            return
        # convert df from pandas to polars
        df = pl.from_pandas(df_pandas)
        # filtered_df = df.filter(pl.col("Reference").str.to_lowercase().str.contains("pmid"))

        df.write_csv(output_file, separator="\t")
        print(f"Data for organism '{organism_name}' has been saved to '{output_file}'.")


@app.command()
def main(
    organism_name: str = typer.Argument(..., help="Name of the organism to fetch data for"),
    output_file: str = typer.Argument(..., help="Path to save the output CSV file"),
) -> None:
    asyncio.run(async_main(organism_name, output_file))


if __name__ == "__main__":
    app()
