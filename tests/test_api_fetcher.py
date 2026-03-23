import aiohttp
import numpy as np
import pandas as pd
import pytest

from pandas.testing import assert_frame_equal

from VPDB_API_Utils.API_Utils.apiFetcher import (
    TableNames,
    fetch_data_for_gene_table,
    fetch_data_for_organism_table,
    fetch_syntenic_for_gene,
)


@pytest.mark.asyncio
async def test_fetch_data_for_gene_table():
    # If this file is called directly, it'll act as a test script
    gene_name = "TGME49_500398"
    db_prefix = "ToxoDB"
    organism_name = "Toxoplasma gondii ME49"

    expected_data_pd = [
        {
            "Gene ID": gene_name,
            "Product": "rhoptry neck protein RON2L2 (sporoRON2)",
            "Alternate?": "No",
            "Evidence Code": "IDA",
            "Reference": "PMID:23940612",
            "Support for Evidence Code Assignment": np.nan,
            "Transcript ID(s)": f"{gene_name}.R297",
            "Assigned By": "Apollo",
        }
    ]
    expected_data_lit = [
        {
            "Gene ID": "TGME49_500398",
            "PubMed ID": "22279555",
            "doi": "10.1371/journal.pone.0029955",
            "Title": "Proteomic analysis of fractionated Toxoplasma oocysts reveals clues to their environmental resistance.",
            "Authors": "Fritz HM, Bowyer PW, Bogyo M, Conrad PA, Boothroyd JC",
        }
    ]
    expected_data_orthologs = [
        {
            "Gene ID": "TGME49_500398",
            "Gene ID.1": "TGME49_500398",
            "Ortholog": "EMH_0041770",
            "ortho_source_id": "EMH_0041770-t26_1",
            "Product": "hypothetical protein, conserved",
            "Organism": "Eimeria mitis Houghton",
            "Protein Length": "830",
            "Reference Strain?": "yes",
            "Syntenic?": "no",
            "User Comment?": "no",
            "sort_key": "tgme49_500398                                                                   9no 9no emh_0041770                                                                     ",
        }
    ]
    expected_data_syntenic = [
        {
            "Gene ID": "TGME49_500398",
            "Gene ID.1": "TGME49_500398",
            "Ortholog": "TGVAND_265120",
            "ortho_source_id": "TGVAND_265120-t30_1",
            "Product": "putative rhoptry neck protein",
            "Organism": "Toxoplasma gondii VAND",
            "Protein Length": "1167",
            "Reference Strain?": "no",
            "Syntenic?": "yes",
            "User Comment?": "no",
            "sort_key": "tgme49_500398                                                                   8yes9no tgvand_265120                                                                   ",
        }
    ]
    expected_df_pd = pd.DataFrame(expected_data_pd)
    expected_df_lit = pd.DataFrame(expected_data_lit)
    expected_df_orthologs = pd.DataFrame(expected_data_orthologs)
    expected_df_syntenic = pd.DataFrame(expected_data_syntenic)

    async with aiohttp.ClientSession() as session:
        # Products
        df = await fetch_data_for_gene_table(
            session=session,
            gene_id=gene_name,
            db_prefix=db_prefix,
            table_name=TableNames.ALL_PRODUCTS.value,
        )
        assert df is not None
        assert set(df.columns) == set(expected_df_pd.columns)
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_pd.reset_index(drop=True),
            check_dtype=False,
        )

        # PubMed
        df = await fetch_data_for_gene_table(
            session=session,
            gene_id=gene_name,
            db_prefix=db_prefix,
            table_name="PubMed",
        )
        assert df is not None
        df = df.head(1)
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_lit.reset_index(drop=True),
            check_dtype=False,
        )

        # Orthologs
        df = await fetch_data_for_gene_table(
            session=session,
            gene_id=gene_name,
            db_prefix=db_prefix,
            table_name="Orthologs",
        )
        assert df is not None
        df = df.head(1)
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_orthologs.reset_index(drop=True),
            check_dtype=False,
        )

        # Syntenic
        df = await fetch_syntenic_for_gene(session, gene_name, db_prefix)
        assert df is not None
        df = df.head(1)
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_syntenic.reset_index(drop=True),
            check_dtype=False,
        )

        # Organism-level products
        df = await fetch_data_for_organism_table(
            session=session,
            org=organism_name,
            db_prefix=db_prefix,
            table_name=TableNames.ALL_PRODUCTS.value,
        )
        df = df[df["Gene ID"] == gene_name].head(1)
        assert not df.empty
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_pd.reset_index(drop=True),
            check_dtype=False,
        )

        # Organism-level PubMed
        df = await fetch_data_for_organism_table(
            session=session,
            org=organism_name,
            db_prefix=db_prefix,
            table_name="PubMed",
        )
        df = df[df["Gene ID"] == gene_name].head(1)
        assert not df.empty
        assert_frame_equal(
            df.reset_index(drop=True),
            expected_df_lit.reset_index(drop=True),
            check_dtype=False,
        )

        # Organism-level Orthologs
        df = await fetch_data_for_organism_table(
            session=session,
            org=organism_name,
            db_prefix=db_prefix,
            table_name="Orthologs",
        )
        df = df[df["Gene ID"] == gene_name]
        assert not df.empty
        assert len(df) == 30

    print("All tests passed!")
