# Schema update history

This file tracks the XSD schema packages used to generate the bindings in this
repository. It is read by `generate_bindings.py` to inject metadata into the generated
`__init__.py` files.

Expected format for each section:

- `binding_dir`: relative path of the binding directory (e.g. `nfe/bindings/v4_0`)
- `version`: short package identifier (e.g. `PL_010e_v1.01`)
- `package`: human-readable package name (e.g. `Pacote de Liberação 010e v1.01`)
- `nota_tecnica`: technical note(s) the package implements
- `published_at`: publication date (YYYY-MM-DD or free text)
- `production_live_from`: date (YYYY-MM-DD) from which the package is deployed in the
  national production environment of its authorizer, i.e. from which XML emitted with it
  is accepted in production. Free text may follow the date.
- `additive`: `true` when every element, attribute and enumeration of the previous
  package is still accepted at the same place, i.e. XML valid under the previous package
  stays valid; `false` when the package moves, renames or drops declarations
- `notes`: free text on the schedule or the compatibility of the package
- `source_url`: download URL on the Fazenda portal

The sections are consolidated by the commit that introduces this mechanism and kept up
to date with the release: every binding package documents the exact published package it
was generated from, and each schema update commit also records its source package in its
commit message. A binding without a section here simply gets no metadata injected.

Release rule read from these fields: a stable nfelib release only carries packages whose
`production_live_from` is past, or that are `additive: true` (the previous layout keeps
being accepted in production; only the new fields wait for the date). A non-additive
package with a future or missing date stays out of master, on its own branch, and is
published as a pre-release until the date, so that homologation testing uses it while
production users of the stable release keep the live layout. nfelib 3.3.1 shipped the
non-additive 2026-11-24 NFS-e package six days before its production date and broke the
OCA/l10n-brazil CI and every emitter of the live layout that upgraded.

## nfe (v4_0)

- binding_dir: `nfe/bindings/v4_0`
- version: `PL_010i`
- package: `Pacote de Liberação 010i (zip PL_010i_v1.02)`
- nota_tecnica: `NT 2025.002 v1.60, NT 2026.011 v1.00`
- published_at: `2026-12-07 (zip build date 2026-12-06)`
- production_live_from: `2026-12-14`
- additive: `false`
- notes:
  `NT 2025.002 v1.60: schema in homologation until 07/12/2026 and in production on 14/12/2026, the same date as the PL_010h it is cumulative over; the validation rules of the new fields follow on 22/03/2027 and 26/04/2027. Everything is additive except competApur, now mandatory in gTransfCred: an NF-e carrying that group without it, valid under PL_010h, is rejected from now on. The other declarations are optional: emit/gIdentificacaoAdicional, emit/gContranotaPR, dest/cCIBObra, dest/gIdentificacaoAdicional, prod/nDPI, the identProd alternative of the specific product choice, det/gPagAntecipado (ide/gPagAntecipado is kept), DFeReferenciado/indRefPerda, gRedBC, indTransicao408, gEstornoCred/dPerda and xDecPag, besides the values 2 and 3 of indBemMovelUsado and 09 of tpNFDebito. det/DFeReferenciado now repeats up to 99 times, so its binding field becomes a list. Only the NFe folder of the zip is bundled: its Evento folder (the RTC events of NT 2026.011) has no binding package here.`
- source_url:
  `https://www.nfe.fazenda.gov.br/portal/exibirArquivo.aspx?conteudo=DPdtd5rxWgs=`

## nfe_dist_dfe (v1_0)

- binding_dir: `nfe_dist_dfe/bindings/v1_0`
- version: `PL_NFeDistDFe_104`
- package: `Pacote de Liberação Distribuição de DF-e v1.04 (zip dir PL_NFeDistDFe_104)`
- nota_tecnica: `NT 2014.002 v1.40, NT Conjunta 2025.001 (CNPJ alfanumérico)`
- published_at: `2026-07-03`
- production_live_from: `2026-07-06`
- additive: `true`
- notes:
  `NT Conjunta 2025.001 (alphanumeric CNPJ): homologação 06/04/2026, produção 06/07/2026. Pattern changes only, no declaration added or removed.`
- source_url:
  `https://www.nfe.fazenda.gov.br/portal/exibirArquivo.aspx?conteudo=IzuP2y0G6hk=`

## bpe (v1_0)

- binding_dir: `bpe/bindings/v1_0`
- version: `PL_BPe_100b_NT2026.004_RTC_1.00`
- package:
  `Pacote de Liberação BPe 1.00b - NT 2026.004 RTC 1.00 (zip PL_BPe_100b_NT2026.004 RTC_1.00)`
- nota_tecnica: `NT 2026.004 RTC v1.00`
- published_at: `2026-10-05`
- production_live_from: `2026-12-14`
- additive: `false`
- notes:
  `RTC production moved from 16/11/2026 to 14/12/2026 by the SVRS notice of 12/11/2026 (NT 2026.004 v1.01); homologation since 26/10/2026. Everything is additive (optional vBPLiq in every modal, enderComp now minOccurs=0, documentation only) except the new [!-ÿ]{8}|[!-ÿ]{10} pattern on cBenef: a benefit code of another length, accepted under NT 2026.002 RTC 1.01, is rejected from now on. Superseded by the 11/11/2026 republication of NT 2026.004 v1.01.`
- source_url:
  `https://www.cte.fazenda.gov.br/portal/exibirArquivo.aspx?conteudo=Sg8mFlS0NF4=`

## cte (v4_0)

- binding_dir: `cte/bindings/v4_0`
- version: `PL_CTe_400_NT2026.005 RTC SN_1.00`
- package:
  `Schemas XML CT-e - NT 2026.005_RTC SN v.1.00 (zip dir PL_CTe_400_NT2026.005 RTC SN_1.00)`
- nota_tecnica: `NT 2026.005 v1.00 (Simples Nacional), NT 2026.004 RTC v1.01`
- published_at: `2026-11-11 (republicado; zip build date 2026-10-15)`
- production_live_from: `2026-12-14`
- additive: `true`
- notes:
  `Cumulative over PL_CTe_400_NT2026.004 RTC_1.00 and additive: the new declarations are all optional (emit/tpRegimeIBSCBS, the gMultaJuros/chCTeRef group of NT 2026.004 v1.01, gTribSN/gIBSSN/gCBSSN of the Simples Nacional, and the two new event schemas evTributacaoSN/evCancTributacaoSN), and xDecPag becomes optional. The SVRS notice of 12/11/2026 moved the NT 2026.004 and NT 2026.005 schemas from 16/11/2026 to 14/12/2026, and NT 2026.005 v1.01 only restates that date. The 412140 Tributação do SN event still has no production date.`
- source_url:
  `https://www.cte.fazenda.gov.br/portal/exibirArquivo.aspx?conteudo=jLXuXo1j17A=`

## mdfe (v3_0)

- binding_dir: `mdfe/bindings/v3_0`
- version: `PL_MDFe_300b_NT012025_1.04`
- package: `Pacote de Liberação MDF-e 3.00b (zip dir PL_MDFe_300b_NT012025_1.05)`
- nota_tecnica: `NT 2025.001`
- published_at: `2026-04-25 (zip build date)`
- production_live_from: `2025-10-06`
- additive: `true`
- notes:
  `NT 2025.001 in production since 06/10/2025. The v1.04 package (25/04/2026) only adds procEmi=4 (PAA) and the alphanumeric CNPJ patterns in the events; no production date was published for these additions.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/MDFE/DownloadArquivoEstatico/?sistema=MDFE&tipoArquivo=2&nomeArquivo=PL_MDFe_300b_NT012025_1.04.zip`

## nfcom (v1_0)

- binding_dir: `nfcom/bindings/v1_0`
- version: `PL_NFCOM_1.00_NT2026.002_RTC_1.01`
- package:
  `Pacote de Liberação NFCom 1.00 - NT 2026.002 RTC 1.01 (zip PL_NFCOM_1.00_NT2026.002 RTC_1.01)`
- nota_tecnica: `NT 2026.002 RTC v1.01 (alinhamento do DFeTiposBasicos)`
- published_at: `2026-05-11 (zip build date)`
- production_live_from: `2026-08-31`
- additive: `false`
- notes:
  `NT 2026.002 RTC v1.01: production 31/08/2026; Rej. 310 (IBS/CBS mandatory for CRT 3) has no production date yet and v1.01a postpones Rej. 261 to 04/01/2027. Drops pISEspec of the v1.00 package, which never reached production.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/NFCOM/DownloadArquivoEstatico/?sistema=NFCOM&tipoArquivo=2&nomeArquivo=PL_NFCOM_1.00_NT2026.002%20RTC_1.01.zip`

## nf3e (v1_0)

- binding_dir: `nf3e/bindings/v1_0`
- version: `PL_NF3E_1.00a_NT2026.002_RTC_1.01`
- package:
  `Pacote de Schemas que acompanha a NT 2026.002 RTC (zip PL_NF3E_1.00a_NT2026.002 RTC_1.01)`
- nota_tecnica: `NT 2026.002 RTC v1.01`
- published_at: `2026-06-29`
- production_live_from: `2026-08-31`
- additive: `false`
- notes:
  `NT 2026.002 RTC v1.01: production 31/08/2026; Rej. 310 (IBS/CBS mandatory for CRT 3) has no production date yet. Drops pISEspec of the v1.00 package, which never reached production.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/NF3E/DownloadArquivoEstatico/?sistema=NF3E&tipoArquivo=2&nomeArquivo=PL_NF3E_1.00a_NT2026.002%20RTC_1.01.zip`

## nfse (v1_0)

- binding_dir: `nfse/bindings/v1_0`
- version: `NFSe-ESQUEMAS_XSD-RTC-v1.02-20261020 (leiaute 1.04.01)`
- package: `esquemas_prod_restrita_20261020.zip`
- nota_tecnica:
  `NT SE/CGNFS-e 009 v1.01 (Anexo VI leiaute 1.04.01, schema 1.02): RTC IBS/CBS, finNFSe at infDPS, cServ order and Simples Nacional fields. Supersedes the 2026-02-09 package in this folder.`
- published_at: `2026-10-20`
- production_live_from: `2026-10-20`
- additive: `false`
- notes:
  `NT SE/CGNFS-e 009 release 1 (leiaute 1.04.01): moves finNFSe to the infDPS root and reorders cServ, so XML of the 2026-02-09 package is not valid anymore. Accepted by the national production environment (emitters authorize with it as of 2026-12-01); the ADN cronograma lists releases 1-3 in production on 2026-12-07. The release 2 package of 2026-11-24 (indDest and dest at the infDPS root) stays out of master until that date (branch nfse-nt009-r2).`
- source_url:
  `https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/producao-restrita/esquemas_prod_restrita_20261020.zip`

## dce (v1_0)

- binding_dir: `dce/bindings/v1_0`
- version: `PL_DCe_v1.00a_NT2024.001v1.00`
- package: `Schemas NT 2024.001 (zip PL_DCe_v1.00a_NT2024.001v1.00)`
- nota_tecnica: `NT 2024.001 v1.00`
- published_at: `2024-10-08`
- production_live_from:
  `2024-10-08 (package publication; the document has been in production since, the switch date is not on the DCE portal listing)`
- additive: `true`
- notes:
  `New document: nfelib had no DC-e binding before, so no previous layout can break. The zip has three folders (dce, evento and consulta), each with its own copy of the shared schemas; they are merged into a single folder. The tiposGeralDCe and xmldsig-core-schema copies are identical; consulta/dceTiposBasico is an older copy that no other file includes and is left out (the dce one is kept).`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/DCE/DownloadArquivoEstatico/?sistema=DCE&tipoArquivo=2&nomeArquivo=PL_DCe_v1.00a_NT2024.001v1.00.zip`

## nfgas (v1_0)

- binding_dir: `nfgas/bindings/v1_0`
- version: `PL_NFGas_NT2026.004_RTC_1.02`
- package: `Nota Técnica 2026.004 RTC v1.02 (zip PL_NFGas_NT2026.004 RTC_1.02)`
- nota_tecnica: `NT 2026.004 RTC v1.02 (MOC NFGas 1.00g, leiaute 1.00)`
- published_at: `2026-12-02`
- production_live_from: `2026-12-14`
- additive: `true`
- notes:
  `NT 2026.004 RTC: homologation since 26/10/2026, production moved from 16/11/2026 to 14/12/2026 (SVRS notice of 12/11/2026). The 1.02 package of 02/12/2026 is the one in force on that date: it adds TRegimeIBSCBS and TTribSN (gTribSN, Simples Nacional) to DFeTiposBasicos and tightens the e-mail pattern of nfgasTiposBasico; of the 20 files, 18 are unchanged since 1.01. New document: nfelib had no NFGas binding before, so nothing of a previous layout is dropped.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/NFGAS/DownloadArquivoEstatico/?sistema=NFGAS&tipoArquivo=2&nomeArquivo=PL_NFGas_NT2026.004%20RTC_1.02.zip`

## nfag (v1_0)

- binding_dir: `nfag/bindings/v1_0`
- version: `PL_NFAg_NT2026.004_RTC_1.02`
- package: `Nota Técnica 2026.004 RTC v1.02 (zip PL_NFAg_NT2026.004 RTC_1.02)`
- nota_tecnica: `NT 2026.004 RTC v1.02 (MOC NFAg 1.00l, leiaute 1.00)`
- published_at: `2026-12-02`
- production_live_from: `2026-12-14`
- additive: `true`
- notes:
  `NT 2026.004 RTC: homologation since 26/10/2026, production moved from 16/11/2026 to 14/12/2026 (SVRS notice of 12/11/2026). The 1.02 package of 02/12/2026 is the one in force on that date: it adds TRegimeIBSCBS and TTribSN (gTribSN, Simples Nacional) to DFeTiposBasicos and tightens the e-mail pattern of nfagTiposBasico; of the 20 files, 18 are unchanged since 1.01. New document: nfelib had no NFAg binding before, so nothing of a previous layout is dropped.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/NFAG/DownloadArquivoEstatico/?sistema=NFAG&tipoArquivo=2&nomeArquivo=PL_NFAg_NT2026.004%20RTC_1.02.zip`

## nfeabi (v1_0)

- binding_dir: `nfeabi/bindings/v1_0`
- version: `PL_NFeABI_1.00_NT2026.001_v1.06`
- package:
  `Pacote de Schemas NFeABI 1.00 [versão 1.06] (zip PL_NFeABI_1.00_NT2026.001_v1.06)`
- nota_tecnica:
  `NT 2026.001 v1.00 (Ajustes no Leiaute e nas Regras de Validação da NF-e ABI)`
- published_at: `2026-11-18`
- production_live_from: `2026-12-14`
- additive: `true`
- notes:
  `NT 2026.001 v1.00: homologation 30/11/2026, production 14/12/2026 (kept by the SVRS notice of 12/11/2026, Obs. 3: the date was already in the original publication). New document: nfelib had no NF-e ABI binding before, so nothing of a previous layout is dropped; the document becomes emitting in production on 14/12/2026. On 21/11/2026 the national NF-e portal still listed only the 1.00 package published on 2026-09-02, older than NT 2026.001; the SVRS package above is the one that implements the NT. The zip also ships a LEIA-ME.txt and a validar_eventos.py helper, which are not committed.`
- source_url:
  `https://dfe-portal.svrs.rs.gov.br/NFABI/DownloadArquivoEstatico/?sistema=NFABI&tipoArquivo=2&nomeArquivo=PL_NFeABI_1.00_NT2026.001_v1.06.zip`

## gnre (v2_0)

- binding_dir: `gnre/bindings/v2_0`
- version: `GNRE_MIC_v2.17 (leiaute 2.00)`
- package:
  `Manual de Integração do Contribuinte GNRE v2.17 (zip baixarManual, 16 XSD, leiautes 1.00 e 2.00)`
- nota_tecnica:
  `Manual de Integração do Contribuinte v2.17; o leiaute 2.00 traz o CNPJ alfanumérico no documento de origem e o qrcodePayload (PIX) no resultado.`
- published_at: `2026-09-03`
- production_live_from: `2021-04-01`
- additive: `true`
- notes:
  `Novo documento: o nfelib não tinha binding de GNRE, então nenhum layout anterior pode quebrar. O leiaute 2.00 é aceito pelo portal desde 02/04/2019 e o leiaute 1.00 deixou de ser aceito em 31/03/2021, então 2.00 é o layout de produção há anos; o pacote ainda traz as mensagens 1.00 que os serviços de consulta usam. Os 16 XSD do pacote v2.17 são byte a byte os da v2.15: v2.16 (25/08/2026) e v2.17 (03/09/2026) só documentam o controle de requisições excessivas (item 3.2.2), que o cliente já trata como HTTP 429 com Retry-After.`
- source_url: `https://www.gnre.pe.gov.br:444/gnre/v/automacao/baixarManual`
