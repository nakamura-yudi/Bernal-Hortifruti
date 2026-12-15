from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, require_permissions
from app.models.frete import Frete
from app.schemas.frete import FreteCreate, FreteRead
from app.schemas.frete_import import ImportacaoPdfConfirmar, ImportacaoPdfPreview, ImportacaoPdfResultado
from app.services.descarga_pdf_parser import RelatorioDescargaInvalido
from app.services.frete_import_service import CargaJaPossuiFretes, FreteImportService, ImportacaoInvalida
from app.services.frete_service import FreteService

TAMANHO_MAXIMO_PDF = 10 * 1024 * 1024

router = APIRouter(prefix="/fretes", tags=["Fretes"])


@router.get("", response_model=list[FreteRead])
def list_fretes(
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:view")),
) -> list[FreteRead]:
    fretes = db.scalars(select(Frete).order_by(Frete.created_at.desc())).all()
    return [FreteRead.model_validate(item) for item in fretes]


@router.post("", response_model=FreteRead, status_code=status.HTTP_201_CREATED)
def create_frete(
    payload: FreteCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:create")),
) -> FreteRead:
    service = FreteService(db)
    try:
        frete = service.create_frete(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FreteRead.model_validate(frete)


@router.post("/importacao-pdf/analisar", response_model=ImportacaoPdfPreview)
def analisar_pdf_descarga(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:create")),
) -> ImportacaoPdfPreview:
    conteudo = file.file.read(TAMANHO_MAXIMO_PDF + 1)
    if len(conteudo) > TAMANHO_MAXIMO_PDF:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="PDF maior que 10 MB.")
    try:
        return FreteImportService(db).analisar(conteudo)
    except RelatorioDescargaInvalido as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/importacao-pdf", response_model=ImportacaoPdfResultado, status_code=status.HTTP_201_CREATED)
def importar_pdf_descarga(
    payload: ImportacaoPdfConfirmar,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:create")),
) -> ImportacaoPdfResultado:
    try:
        fretes = FreteImportService(db).importar(payload)
    except CargaJaPossuiFretes as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ImportacaoInvalida as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ImportacaoPdfResultado(fretes_criados=len(fretes), frete_ids=[frete.id for frete in fretes])


@router.put("/{frete_id}", response_model=FreteRead)
def update_frete(
    frete_id: int,
    payload: FreteCreate,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:edit")),
) -> FreteRead:
    service = FreteService(db)
    try:
        frete = service.update_frete(frete_id, payload)
    except ValueError as exc:
        detail = str(exc)
        status_code = status.HTTP_404_NOT_FOUND if "not found" in detail.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=status_code, detail=detail) from exc
    return FreteRead.model_validate(frete)


@router.delete("/{frete_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_frete(
    frete_id: int,
    db: Session = Depends(get_db),
    _current_user=Depends(require_permissions("freight:edit")),
) -> None:
    service = FreteService(db)
    try:
        service.delete_frete(frete_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
