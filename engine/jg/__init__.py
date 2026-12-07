"""The Job Guarantee modeller: a second tool on top of the capacity check.

The capacity check asks where a spending programme would press on labour
already in short supply. This asks the other question: how many people are
available for work in each member state, what it would cost to offer each of
them a job, and what the public accounts would get back. Its figures, limits
and wording are its own; nothing here changes a capacity check result.

Modules:

* ``params``        the parameters of a run
* ``assumptions``   every judgement as a named assumption, with review status
* ``data``          the processed Eurostat tables (``jg_*.parquet``)
* ``participants``  who could take a place, by group, under each uptake preset
* ``pipeline``      a full run, saved to ``data/processed/jg_runs/<run_id>/``
"""
