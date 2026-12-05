# Kurulum (bir kez yapılır)

## 1. Depo adı

Profil sayfasında görünen README yalnızca adı kullanıcı adıyla aynı olan **herkese açık** depodan okunur.
`githubgorunum` deposunda: Settings > General > Repository name > `yusufknsz` > Rename.
Depo Public olmalı.

## 2. Okuma anahtarı

GitHub > Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token

- Repository access: **All repositories**
- Repository permissions: **Metadata: Read-only** (başka izin verme)
- Account permissions: boş
- Süre: istediğin kadar; süresi dolunca kartlar güncellenmeyi bırakır, yenisini yapıştırırsın.

Anahtarı kimseyle paylaşma, sohbete ya da dosyaya yazma.

## 3. Anahtarı depoya ekle

Depo > Settings > Secrets and variables > Actions > New repository secret

- Name: `PROFILE_TOKEN`
- Secret: anahtar

## 4. İlk güncelleme

Depo > Actions > "Update profile cards" > Run workflow.
Sonrasında her gün kendiliğinden yenilenir.

## 5. Gizli katkıları yeşil karelerde göster

Profil sayfası > katkı grafiğinin üstündeki "Contribution settings" > **Private contributions**.
Yalnızca sayı görünür; depo adı ve içerik görünmez.

Bir commit'in sayılması için commit e-postasının GitHub hesabında kayıtlı olması gerekir
(Settings > Emails).

## Gizli proje kartları

`config/profile.json` içindeki `quests` listesine eklenir. Buraya yazılan her şey herkese açıktır.

```json
{ "title": "Mobile puzzle games", "tags": "Unity" }
```

Başlık en çok 40, etiket en çok 20 karakter.

Tıklanabilir tuş için karta `button` (tuş yazısı) ve `link` (adres) ekle; tuşlar görev günlüğünün altında çıkar.

## Önizleme

```
python scripts/generate.py --demo
```

`preview/index.html` uydurma sayılarla açılır. `preview/` depoya gönderilmez.
