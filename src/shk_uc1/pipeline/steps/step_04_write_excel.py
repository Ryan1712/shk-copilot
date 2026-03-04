"""
Step 04 - Write Excel Draft

Generates draft Excel output.
(Currently stub implementation)
"""

def step_04_write_excel(ctx, settings) -> None:
    """
    Write draft Excel file (stub).

    Args:
        ctx: PipelineContext
        settings: Settings

    Returns:
        None

    Raise:
        None
    """
    excel_dir = ctx.job_dir / "04_excel"
    excel_path = excel_dir / "draft.xlsx"

    excel_path.write_text("Stub Excel content")

    ctx.draft_excel_path = excel_path