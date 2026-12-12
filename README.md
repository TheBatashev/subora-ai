# Subora для ИИ-ассистентов

> Настрой поддомен **myapp.subora.ru** на IP **203.0.113.10** и проверь DNS.

Плагин для Codex и Claude Code создаёт DNS-записи и показывает ваши поддомены. Работает с **subora.ru** и **subora.online**, IPv4 и IPv6. Всё привязано к вашему аккаунту в [Telegram-боте Subora](https://t.me/SuboraDNSBot). Бесплатно доступны 5 поддоменов плюс бонусные места.

Адреса в примерах предназначены для документации. Замените их на IP своего сервера.

## 1. Установите плагин

Понадобятся Git, Python 3.11+ и доступ к `https://api.subora.ru`. Дополнительных пакетов Python нет.

**Codex** · выполните в терминале

```sh
codex plugin marketplace add TheBatashev/subora-ai
codex plugin add subora@subora-ai
```

**Claude Code** · выполните в терминале

```sh
claude plugin marketplace add TheBatashev/subora-ai
claude plugin install subora@subora-ai
```

**Другие ассистенты** · скачайте репозиторий и подключите каталог [subdomains](plugins/subora/skills/subdomains) целиком, включая `SKILL.md` и `scripts`. Нужна поддержка локальных навыков и запуска Python.

## 2. Подключите аккаунт

Откройте [@SuboraDNSBot](https://t.me/SuboraDNSBot) в личном чате. Нажмите /start, примите условия и выберите **🔑 Получить API-токен** или отправьте /token. Нажмите **Получить токен**, дождитесь активации и скопируйте токен.

Передайте его процессу ассистента через переменную окружения `SUBORA_TOKEN`. Вводите токен только в скрытом поле терминала. Не отправляйте его в чат и не сохраняйте в репозитории.

**PowerShell на Windows**

```powershell
$secret = Read-Host 'Токен Subora' -AsSecureString
$env:SUBORA_TOKEN = [pscredential]::new('subora', $secret).GetNetworkCredential().Password
$secret.Dispose()
```

**Bash или Zsh на Linux и macOS**

```sh
read -rs SUBORA_TOKEN
export SUBORA_TOKEN
echo
```

В том же окне запустите `codex` или `claude`. Эти команды задают переменную только для текущего сеанса и дочерних процессов. Если среда изолирует переменные, предоставьте доступ к `SUBORA_TOKEN` через её настройки секретов. После работы закройте терминал.

## 3. Напишите ассистенту

- «Покажи мои поддомены Subora. Сколько ещё можно создать?»
- «Настрой поддомен portfolio.subora.online на IP 203.0.113.10 и проверь DNS».
- «Создай для проекта atlas-web.subora.ru запись AAAA с адресом 2001:db8::42».

Плагин вернёт имя, IP и тип записи. Если имя уже принадлежит вам и IP совпадает, повторный запрос не займёт ещё одно место. Проверка DNS использует системный резолвер, поэтому после создания возможна задержка. Настройка веб-сервера и HTTPS выполняется отдельно.

## Управление доступом

Токен разрешает получать список ваших записей и создавать новые в пределах общего лимита бота и API. Сменить IP или удалить запись можно в боте через «Мои поддомены». На аккаунт доступен один токен для ассистентов. При замене обновите переменную во всех клиентах. При утечке сразу выберите /token → **Отозвать токен**. Домены сохранятся.

## Для разработчиков

[Описание API](https://api.subora.ru/docs) · [Схема OpenAPI](https://api.subora.ru/openapi.json) · [Клиент Python](plugins/subora/skills/subdomains/scripts/subora.py)

Оба метода используют HTTPS и заголовок `Authorization: Bearer <SUBORA_TOKEN>`. Telegram ID сервер определяет сам.

| Запрос | Результат |
| --- | --- |
| `GET /v1/subdomains` | Активные записи и лимит. Значение `null` означает безлимит |
| `POST /v1/subdomains` | JSON `{"name":"portfolio","zone":"subora.online","ip":"203.0.113.10"}`. Код 201 при создании, 200 при точном повторе |

При 401 проверьте токен, при 403 — лимит и статус аккаунта. Если имя занято, API вернёт 409. При 422 проверьте имя, зону и IP. После таймаута или ошибки 5xx проверьте список перед повтором.

Из корня репозитория можно проверить доступ без ассистента

```sh
python -I plugins/subora/skills/subdomains/scripts/subora.py list
```

Тесты без доступа к сети и без настоящего токена

```sh
python -m unittest discover -s tests -v
```

Справка по форматам плагинов доступна у [OpenAI](https://developers.openai.com/plugins/build/plugins) и [Anthropic](https://code.claude.com/docs/en/plugins/create-marketplace).
