from fastapi import APIRouter

from app.api.v1.endpoints import (
    audit,
    auth,
    cargas,
    company_product_prices,
    coletas,
    contas_firma,
    diesel,
    embalagens,
    veiculos,
    firmas,
    fretes,
    freight_rates,
    pagamentos,
    permissions,
    produtores,
    produtos,
    roles,
    services,
    tipos_manutencao,
    manutencoes,
    users,
    package_deliveries,
    package_stock,
    reports,
)

router = APIRouter()

router.include_router(audit.router)
router.include_router(auth.router)
router.include_router(company_product_prices.router)
router.include_router(users.router)
router.include_router(roles.router)
router.include_router(permissions.router)
router.include_router(produtores.router)
router.include_router(produtos.router)
router.include_router(firmas.router)
router.include_router(cargas.router)
router.include_router(veiculos.router)
router.include_router(fretes.router)
router.include_router(embalagens.router)
router.include_router(coletas.router)
router.include_router(freight_rates.router)
router.include_router(services.router)
router.include_router(tipos_manutencao.router)
router.include_router(manutencoes.router)
router.include_router(diesel.tanks_router)
router.include_router(diesel.entries_router)
router.include_router(diesel.fuelings_router)
router.include_router(package_deliveries.router)
router.include_router(package_stock.router)
router.include_router(pagamentos.router)
router.include_router(contas_firma.router)
router.include_router(reports.router)
