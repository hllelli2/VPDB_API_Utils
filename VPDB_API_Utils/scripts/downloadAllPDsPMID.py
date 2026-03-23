import asyncio
from pathlib import Path
from typing import Optional

import aiohttp
import polars as pl
import typer

from VPDB_API_Utils.API_Utils.apiFetcher import fetch_data_for_organism_table

app = typer.Typer()


async def async_main(
    input_file: Path,
    output_file: Path,
) -> None:

    if not Path(input_file).is_file():
        print(f"Input file '{input_file}' does not exist.")
        return

    data_path = Path(input_file)

    df = pl.read_csv(data_path, separator="\t")

    # if organism_name not in df["Organism"].to_list():
    #     print(f"Organism '{organism_name}' not found in the dataset.")
    #     return

    # db_prefix = df.filter(pl.col("Organism") == organism_name).select("VEuPathDB Project").to_series()[0]

    dfs = []

    prefixes = df["VEuPathDB Project"].to_list()
    for i, organism_name in enumerate(df["Organism"].to_list()):
        print(f"Processing organism: {organism_name}")
        db_prefix = prefixes[i]

        async with aiohttp.ClientSession() as session:
            try:
                df_pandas = await fetch_data_for_organism_table(session=session, org=organism_name, db_prefix=db_prefix)
            except Exception as e:
                print(f"Error occurred while fetching data for organism '{organism_name}': {e}")
                continue
            if df_pandas is None:
                print(f"No data found for organism '{organism_name}'.")
                continue
            # convert df from pandas to polars
            df = pl.from_pandas(df_pandas)
            filtered_df = df.filter(pl.col("Reference").str.to_lowercase().str.contains("pmid"))

            dfs.append(filtered_df)

    if dfs:
        final_df = pl.concat(dfs)
        final_df.write_csv(output_file, separator="\t")
        print(f"Data for all organisms has been saved to '{output_file}'.")


@app.command()
def main(
    output_file: Path = typer.Argument(..., help="Path to save the output CSV file"),
    input_file: Optional[Path] = typer.Option(
        None,
        help="Path to the input TSV file which has the list of organisms and their corresponding VEuPathDB projects, default is 'data/organisms_full_082025.csv'",
    ),
) -> None:
    # if nothing was given, use the default file

    if input_file is None:
        input_file = Path(__file__).parent.parent / "data" / "organisms_full_082025.csv"

    asyncio.run(async_main(input_file, output_file))


if __name__ == "__main__":
    app()
