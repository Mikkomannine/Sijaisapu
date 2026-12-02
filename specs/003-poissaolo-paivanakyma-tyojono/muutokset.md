# 003 – Muutosehdotukset

## M-1 Rajapinnan 422-vastauksen kaksi muotoa OpenAPI-skeemassa (toteutus T4, 2026-12-02)

**Havainto:** design ilmoittaa reitin `POST /api/absences` virheiksi sekä `422 AbsenceErrorResponse` (päivät ja siivooja) että `422 FastAPI-validointi` (tyyppivirhe ja ylimääräinen kenttä, esim. `reason`, AC-1). Kun koodi 422 ilmoitetaan reitin `responses`-parametrissa mallilla `AbsenceErrorResponse`, FastAPI jättää oman `HTTPValidationError`-skeemansa pois tämän reitin 422-vastauksesta. Generoiduissa tyypeissä (`schema.d.ts`) 422 on siksi aina `{code, detail: string}`, vaikka validointivirhe palauttaa listamuotoisen `detail`-kentän. Sama koskee T5:n ja T6:n reittejä.

**Vaikutus nyt:** käytös on oikein, ja testit menevät läpi. Frontendin `ApiError` (T8) ohittaa jo designin mukaan listamuotoisen `detail`-kentän, joten käyttöliittymä ei hajoa. Ero näkyy vain siinä, että OpenAPI-kuvaus ja generoidut tyypit ovat 422:n osalta liian kapeat. T4:ssä vastauksen kuvaukseen (`description`) lisättiin maininta validointivirheen eri muodosta.

**Vaihtoehdot:**
1. **Ennallaan** (nykyinen toteutus): kuvaus kertoo kaksi muotoa, skeema näyttää vain liiketoimintavirheen. Ei lisätyötä.
2. **Molemmat muodot skeemaan:** 422-vastaukseksi `AbsenceErrorResponse | ValidationErrorResponse`, jossa `ValidationErrorResponse` on oma Pydantic-malli FastAPI:n validointivirheen muodolle (`detail: list[...]`). Tyypit ovat tarkat, mutta malli toistaa FastAPI:n sisäisen rakenteen.
3. **Liiketoimintavirheille eri koodi** (esim. 400): muuttaisi P-024:n ja specin, ei suositella.

**Suositus:** vaihtoehto 1. Frontend käsittelee molemmat muodot jo designin mukaan, eikä demon laajuus vaadi tarkempaa skeemaa.

**Päätös:** vaihtoehto 1, ennallaan (kehittäjän päätös 2026-12-02, M-1).
