"""رابط خط فرمان فاز ۱ — برای آزمایش خط لولهٔ استخراج بدون UI.

نمونه‌ها::

    # دموی آفلاین (بدون نیاز به سایت واقعی)
    python -m woochin.cli demo

    # تست اتصال به API
    python -m woochin.cli test-connection --source api \\
        --url https://example.com --key ck_xxx --secret cs_xxx

    # استخراج واقعی از API
    python -m woochin.cli extract --source api \\
        --url https://example.com --key ck_xxx --secret cs_xxx --limit 20

    # استخراج با اسکرپر
    python -m woochin.cli extract --source scraper \\
        --url https://example.com/shop --limit 20

    # مدیریت پروژه‌ها
    python -m woochin.cli projects
    python -m woochin.cli show 1
    python -m woochin.cli delete 1
"""

from __future__ import annotations

import argparse
import logging
import sys

from woochin.config import get_settings
from woochin.core.connectors.base import ConnectorError, SourceConnector
from woochin.core.connectors.source import ApiSource, ScraperSource, normalize_api_product
from woochin.core.connectors.source.fetcher import HttpxFetcher
from woochin.core.logging_config import setup_logging
from woochin.core.pipeline import ExtractionFilters, ExtractionPipeline
from woochin.core.storage import Database, ProductRepository, ProjectKind, ProjectRepository

# ── کمک‌توابع نمایش ──────────────────────────────────────────────
LINE = "─" * 60


def _force_utf8_output() -> None:
    """تنظیم خروجی به UTF-8 تا کنسول ویندوز با متن فارسی دچار خطا نشود."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


def _print_header(title: str) -> None:
    print(f"\n{LINE}\n  {title}\n{LINE}")


def _make_progress():
    def progress(done: int, total: int | None, message: str) -> None:
        total_str = str(total) if total is not None else "?"
        sys.stdout.write(f"\r  پیشرفت: {done}/{total_str} — {message[:40]:<40}")
        sys.stdout.flush()

    return progress


def _build_source(args: argparse.Namespace, settings) -> SourceConnector:
    """ساخت کانکتور منبع از آرگومان‌های خط فرمان."""
    if args.source == "api":
        if not (args.url and args.key and args.secret):
            raise SystemExit("خطا: برای منبع API باید --url و --key و --secret بدهید.")
        return ApiSource.from_credentials(
            args.url,
            args.key,
            args.secret,
            per_page=settings.per_page,
            timeout=settings.http_timeout,
            verify_ssl=not args.no_verify_ssl,
            query_string_auth=args.query_auth,
            max_retries=settings.max_retries,
        )
    # scraper
    if not args.url:
        raise SystemExit("خطا: برای اسکرپر باید --url صفحهٔ فروشگاه/دسته بدهید.")
    fetcher = HttpxFetcher(
        delay=settings.scrape_delay,
        timeout=settings.http_timeout,
        user_agent=settings.user_agent,
        verify_ssl=not args.no_verify_ssl,
        max_retries=settings.max_retries,
    )
    return ScraperSource(
        args.url,
        fetcher=fetcher,
        with_details=not args.no_details,
        max_pages=args.max_pages,
    )


def _build_filters(args: argparse.Namespace) -> ExtractionFilters:
    return ExtractionFilters(
        category_id=getattr(args, "category_id", None),
        category_slug=getattr(args, "category_slug", None),
        min_price=getattr(args, "min_price", None),
        max_price=getattr(args, "max_price", None),
        stock_status=getattr(args, "stock", None),
        limit=getattr(args, "limit", None),
    )


# ── دستورها ──────────────────────────────────────────────────────
def cmd_demo(args: argparse.Namespace, db: Database) -> int:
    from woochin.samples import sample_raw_products

    _print_header("دموی آفلاین — نرمال‌سازی دادهٔ نمونه")
    products = [normalize_api_product(raw, variations) for raw, variations in sample_raw_products()]

    with db.session() as session:
        project = ProjectRepository(session).create(
            args.name, kind=ProjectKind.EXTRACTION, source_type="demo"
        )
        project_id = project.id
        inserted, updated = ProductRepository(session).upsert_many(project_id, products)

    print(f"  پروژهٔ «{args.name}» (شناسه {project_id}) ساخته شد.")
    print(f"  {inserted} محصول درج و {updated} محصول به‌روزرسانی شد.\n")
    _show_project(db, project_id, limit=50)
    print("\n  ✅ دمو با موفقیت اجرا شد. حالا می‌توانید با «projects» و «show» آن را ببینید.")
    return 0


def cmd_test_connection(args: argparse.Namespace, db: Database) -> int:
    _, settings = get_settings()
    _print_header("تست اتصال")
    source = _build_source(args, settings)
    try:
        result = source.test_connection()
    finally:
        source.close()
    mark = "✅" if result.ok else "❌"
    print(f"  {mark} {result.message}")
    if result.details:
        for key, value in result.details.items():
            print(f"     - {key}: {value}")
    return 0 if result.ok else 1


def cmd_extract(args: argparse.Namespace, db: Database) -> int:
    _, settings = get_settings()
    _print_header(f"استخراج از منبع «{args.source}»")
    source = _build_source(args, settings)
    filters = _build_filters(args)

    with db.session() as session:
        project = ProjectRepository(session).create(
            args.name,
            kind=ProjectKind.EXTRACTION,
            source_type=args.source,
            base_url=args.url or "",
        )
        project_id = project.id
    print(f"  پروژهٔ «{args.name}» (شناسه {project_id}) ساخته شد.\n")

    pipeline = ExtractionPipeline(source, db)
    try:
        result = pipeline.run(project_id, filters, progress=_make_progress())
    finally:
        source.close()

    print()  # پایان خط پیشرفت
    if result.error:
        print(f"  ❌ استخراج با خطا متوقف شد: {result.error}")
    print(
        f"  دریافت‌شده: {result.total_emitted} | درج: {result.inserted} | "
        f"به‌روزرسانی: {result.updated} | لغو: {'بله' if result.cancelled else 'خیر'}"
    )
    print(f"  شناسهٔ job: {result.job_id}")
    if result.total_emitted:
        print()
        _show_project(db, project_id, limit=20)
    return 0 if result.ok else 1


def cmd_projects(args: argparse.Namespace, db: Database) -> int:
    _print_header("پروژه‌ها")
    with db.session() as session:
        repo = ProjectRepository(session)
        projects = repo.list()
        if not projects:
            print("  هیچ پروژه‌ای وجود ندارد. با «demo» یا «extract» یکی بسازید.")
            return 0
        print(f"  {'شناسه':>5} | {'نوع':<10} | {'منبع':<8} | {'تعداد':>6} | نام")
        print(f"  {'-'*5}-+-{'-'*10}-+-{'-'*8}-+-{'-'*6}-+-{'-'*20}")
        for p in projects:
            count = repo.product_count(p.id)
            print(f"  {p.id:>5} | {p.kind:<10} | {p.source_type:<8} | {count:>6} | {p.name}")
    return 0


def cmd_show(args: argparse.Namespace, db: Database) -> int:
    _show_project(db, args.project_id, limit=args.limit, header=True)
    return 0


def cmd_delete(args: argparse.Namespace, db: Database) -> int:
    with db.session() as session:
        repo = ProjectRepository(session)
        project = repo.get(args.project_id)
        if project is None:
            print(f"  ❌ پروژهٔ {args.project_id} یافت نشد.")
            return 1
        name = project.name
        count = repo.product_count(args.project_id)
        repo.delete(args.project_id)
    print(f"  🗑️ پروژهٔ «{name}» و {count} محصول مرتبط آن کاملاً حذف شد.")
    return 0


def _show_project(db: Database, project_id: int, *, limit: int = 20, header: bool = False) -> None:
    with db.session() as session:
        proj_repo = ProjectRepository(session)
        prod_repo = ProductRepository(session)
        project = proj_repo.get(project_id)
        if project is None:
            print(f"  ❌ پروژهٔ {project_id} یافت نشد.")
            return
        if header:
            _print_header(f"پروژه: {project.name} (شناسه {project.id})")
            print(f"  نوع: {project.kind} | منبع: {project.source_type} | نشانی: {project.base_url}")
            print(f"  تعداد کل محصولات: {prod_repo.count(project_id)}\n")
        rows = prod_repo.list_rows(project_id, limit=limit)
        print(f"  {'شناسه':>5} | {'نوع':<8} | {'قیمت':>10} | {'SKU':<14} | نام")
        print(f"  {'-'*5}-+-{'-'*8}-+-{'-'*10}-+-{'-'*14}-+-{'-'*20}")
        for r in rows:
            price = r.sale_price or r.regular_price or "—"
            print(f"  {r.id:>5} | {r.type:<8} | {price:>10} | {(r.sku or '—'):<14} | {r.name}")


# ── ساخت پارسر ───────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="woochin", description="WooChin — ابزار مهاجرت محصولات ووکامرس (فاز ۱: استخراج)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # دمو
    p_demo = sub.add_parser("demo", help="دموی آفلاین با دادهٔ نمونه")
    p_demo.add_argument("--name", default="دموی نمونه", help="نام پروژه")
    p_demo.set_defaults(func=cmd_demo)

    # آرگومان‌های مشترک منبع
    def add_source_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--source", choices=["api", "scraper"], default="api")
        p.add_argument("--url", help="نشانی سایت (API) یا صفحهٔ فروشگاه/دسته (scraper)")
        p.add_argument("--key", help="consumer key (فقط API)")
        p.add_argument("--secret", help="consumer secret (فقط API)")
        p.add_argument("--query-auth", action="store_true", help="ارسال کلید/سکرت در کوئری")
        p.add_argument("--no-verify-ssl", action="store_true", help="نادیده‌گرفتن گواهی SSL")
        p.add_argument("--no-details", action="store_true", help="اسکرپر: فقط لیستینگ، بدون صفحهٔ محصول")
        p.add_argument("--max-pages", type=int, default=10, help="اسکرپر: سقف صفحات لیستینگ")

    # تست اتصال
    p_test = sub.add_parser("test-connection", help="بررسی اتصال منبع")
    add_source_args(p_test)
    p_test.set_defaults(func=cmd_test_connection)

    # استخراج
    p_extract = sub.add_parser("extract", help="استخراج و کش محصولات")
    add_source_args(p_extract)
    p_extract.add_argument("--name", default="استخراج جدید", help="نام پروژه")
    p_extract.add_argument("--limit", type=int, help="حداکثر تعداد محصول")
    p_extract.add_argument("--category-id", type=int, help="فیلتر شناسهٔ دسته (API)")
    p_extract.add_argument("--category-slug", help="فیلتر اسلاگ دسته (scraper)")
    p_extract.add_argument("--min-price", type=float, help="حداقل قیمت")
    p_extract.add_argument("--max-price", type=float, help="حداکثر قیمت")
    p_extract.add_argument("--stock", choices=["instock", "outofstock", "onbackorder"], help="وضعیت موجودی")
    p_extract.set_defaults(func=cmd_extract)

    # فهرست پروژه‌ها
    p_projects = sub.add_parser("projects", help="فهرست پروژه‌ها")
    p_projects.set_defaults(func=cmd_projects)

    # نمایش پروژه
    p_show = sub.add_parser("show", help="نمایش محصولات یک پروژه")
    p_show.add_argument("project_id", type=int)
    p_show.add_argument("--limit", type=int, default=30)
    p_show.set_defaults(func=cmd_show)

    # حذف پروژه
    p_delete = sub.add_parser("delete", help="حذف کامل یک پروژه")
    p_delete.add_argument("project_id", type=int)
    p_delete.set_defaults(func=cmd_delete)

    return parser


def main(argv: list[str] | None = None) -> int:
    _force_utf8_output()
    paths, settings = get_settings()
    setup_logging(level=logging.INFO, log_file=paths.log_file)

    parser = build_parser()
    args = parser.parse_args(argv)
    db = Database.from_path(paths.db_path)

    try:
        return args.func(args, db)
    except ConnectorError as exc:
        print(f"\n  ❌ {exc.user_message}")
        return 1
    except KeyboardInterrupt:
        print("\n  ⏹️ لغو شد.")
        return 130
    finally:
        db.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
