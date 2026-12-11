import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ApiError
from app.database.models import Product, ProductTranslation
from app.database.session import get_db
from app.modules.audit.service import record
from app.modules.organizations.deps import WRITE_ROLES, MemberContext, current_member, require_role

from . import service
from .schemas import (
    DashboardSummary,
    Language,
    MaterialsPut,
    ProductCreate,
    ProductOut,
    ProductPage,
    ProductSummary,
    ProductUpdate,
    Readiness,
    TranslationPut,
)

router = APIRouter(tags=["products"])
writer = require_role(*WRITE_ROLES)
ProductId = Annotated[uuid.UUID, Path(description="Product id")]
_ERR: dict[int | str, dict[str, Any]] = {401: {}, 403: {}, 404: {}, 409: {}, 422: {}}


def _duplicate_sku() -> ApiError:
    return ApiError(409, "A product with this SKU already exists", "", "duplicate_sku")


@router.get("/products", response_model=ProductPage, responses={401: {}, 403: {}})
def list_products(
    ctx: MemberContext = Depends(current_member),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    q: str | None = Query(None, max_length=100, description="Search SKU, model or product name"),
    status_filter: Literal["DRAFT", "ARCHIVED"] | None = Query(None, alias="status"),
) -> ProductPage:
    stmt = select(Product).where(Product.organization_id == ctx.organization_id)
    if status_filter:
        stmt = stmt.where(Product.status == status_filter)
    if q:
        like = f"%{q.strip().replace('%', r'\%').replace('_', r'\_')}%"
        names = select(ProductTranslation.product_id).where(ProductTranslation.product_name.ilike(like))
        stmt = stmt.where(or_(Product.sku.ilike(like), Product.model_name.ilike(like), Product.id.in_(names)))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.options(
            selectinload(Product.materials), selectinload(Product.translations), selectinload(Product.passport)
        )
        .order_by(Product.updated_at.desc(), Product.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        ProductSummary.model_validate(
            {
                "id": p.id,
                "sku": p.sku,
                "granularity": p.granularity,
                "status": p.status,
                "draft_revision": p.draft_revision,
                "updated_at": p.updated_at,
                "composition_total_basis_points": service.composition_total(p),
                "name": {t.language: t.product_name for t in p.translations if t.product_name},
                "published_version": p.passport.current_version if p.passport else None,
                "public_id": p.passport.public_id if p.passport and p.passport.current_version else None,
            }
        )
        for p in rows
    ]
    return ProductPage(items=items, total=total, page=page, page_size=page_size)


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED, responses=_ERR)
def create_product(
    body: ProductCreate, request: Request, ctx: MemberContext = Depends(writer), db: Session = Depends(get_db)
) -> ProductOut:
    data = body.model_dump(exclude={"translations", "materials"})
    data["attributes"] = data["attributes"] or {}
    product = Product(
        organization_id=ctx.organization_id, created_by=ctx.user.id, draft_revision=1, status="DRAFT", **data
    )
    product.materials, product.translations = [], []
    service.set_materials(product, body.materials)
    for lang, t in body.translations.items():
        service.set_translation(product, lang, t)
    db.add(product)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _duplicate_sku() from None
    record(
        db,
        request,
        "product.create",
        "product",
        str(product.id),
        ctx.user.id,
        ctx.organization_id,
        {"sku": product.sku},
    )
    db.commit()
    return service.to_out(service.load(db, ctx.organization_id, product.id))


@router.get("/products/{product_id}", response_model=ProductOut, responses=_ERR)
def get_product(
    product_id: ProductId, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> ProductOut:
    return service.to_out(service.load(db, ctx.organization_id, product_id))


@router.patch("/products/{product_id}", response_model=ProductOut, responses=_ERR)
def update_product(
    product_id: ProductId,
    body: ProductUpdate,
    request: Request,
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = service.load(db, ctx.organization_id, product_id, for_update=True)
    service.check_editable(product, body.expected_revision)
    changes = body.model_dump(exclude_unset=True, exclude={"expected_revision"})
    for field in ("sku", "granularity"):
        if field in changes and changes[field] is None:
            raise ApiError(422, f"{field} cannot be empty", "", "validation_error")
    if "attributes" in changes and changes["attributes"] is None:
        changes["attributes"] = {}
    for field, value in changes.items():
        setattr(product, field, value)
    service.bump(product)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise _duplicate_sku() from None
    record(
        db,
        request,
        "product.update",
        "product",
        str(product.id),
        ctx.user.id,
        ctx.organization_id,
        {"fields": sorted(changes), "revision": product.draft_revision},
    )
    db.commit()
    db.expire_all()
    return service.to_out(service.load(db, ctx.organization_id, product_id))


@router.put("/products/{product_id}/materials", response_model=ProductOut, responses=_ERR)
def put_materials(
    product_id: ProductId,
    body: MaterialsPut,
    request: Request,
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = service.load(db, ctx.organization_id, product_id, for_update=True)
    service.check_editable(product, body.expected_revision)
    service.set_materials(product, body.materials, db)
    service.bump(product)
    db.flush()
    record(
        db,
        request,
        "product.materials",
        "product",
        str(product.id),
        ctx.user.id,
        ctx.organization_id,
        {"count": len(body.materials), "revision": product.draft_revision},
    )
    db.commit()
    db.expire_all()
    return service.to_out(service.load(db, ctx.organization_id, product_id))


@router.put("/products/{product_id}/translations/{language}", response_model=ProductOut, responses=_ERR)
def put_translation(
    product_id: ProductId,
    language: Language,
    body: TranslationPut,
    request: Request,
    ctx: MemberContext = Depends(writer),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = service.load(db, ctx.organization_id, product_id, for_update=True)
    service.check_editable(product, body.expected_revision)
    service.set_translation(product, language, body)
    service.bump(product)
    db.flush()
    record(
        db,
        request,
        "product.translation",
        "product",
        str(product.id),
        ctx.user.id,
        ctx.organization_id,
        {"language": language, "revision": product.draft_revision},
    )
    db.commit()
    db.expire_all()
    return service.to_out(service.load(db, ctx.organization_id, product_id))


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_ERR)
def archive_product(
    product_id: ProductId, request: Request, ctx: MemberContext = Depends(writer), db: Session = Depends(get_db)
) -> Response:
    """Archives (never hard-deletes): history and future published versions must stay intact."""
    product = service.load(db, ctx.organization_id, product_id, for_update=True)
    if product.status != "ARCHIVED":
        product.status = "ARCHIVED"
        service.bump(product)
        record(db, request, "product.archive", "product", str(product.id), ctx.user.id, ctx.organization_id)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/products/{product_id}/readiness", response_model=Readiness, responses=_ERR)
def get_readiness(
    product_id: ProductId, ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)
) -> Readiness:
    return service.readiness(service.load(db, ctx.organization_id, product_id))


@router.get("/dashboard/summary", response_model=DashboardSummary, responses={401: {}, 403: {}})
def dashboard_summary(ctx: MemberContext = Depends(current_member), db: Session = Depends(get_db)) -> DashboardSummary:
    products = db.scalars(
        select(Product)
        .where(Product.organization_id == ctx.organization_id)
        .options(selectinload(Product.materials), selectinload(Product.translations))
    ).all()
    drafts = [p for p in products if p.status == "DRAFT"]
    return DashboardSummary(
        total_products=len(products),
        draft_products=len(drafts),
        archived_products=len(products) - len(drafts),
        drafts_ready_to_publish=sum(1 for p in drafts if service.readiness(p).ready),
    )
