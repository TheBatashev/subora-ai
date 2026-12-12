# Subora для ИИ-ассистентов

Скопируйте эту строку в Codex и подставьте свой токен из [@SuboraDNSBot → /token](https://t.me/SuboraDNSBot).

```text
Codex, настрой https://github.com/TheBatashev/subora-ai, вот токен: <ТОКЕН>
```

Токен останется в истории чата. Если хотите сохранить его только на своём устройстве, выберите ручную настройку ниже.

### Теперь просто напишите

> Настрой поддомен myapp.subora.ru на IP 203.0.113.10 и проверь DNS.

> Покажи мои поддомены и сколько ещё можно создать.

Замените IP из примера на адрес вашего сервера. Доступно **5 бесплатных поддоменов** плюс бонусные места. Поддерживаются **subora.ru**, **subora.online**, IPv4 и IPv6.

<details>
<summary>Инструкция для Codex при подключении по ссылке</summary>

Если пользователь попросил настроить Subora, проверьте исходники плагина и используйте команды установки Codex из раздела ниже в рамках разрешений пользователя. Для подключения нужен Python 3.11+. Скрипт находится в [plugins/subora/skills/subdomains/scripts/subora.py](plugins/subora/skills/subdomains/scripts/subora.py) в установленном плагине или локальной копии этого репозитория.

Передайте предоставленный токен по стандартному вводу в `python -I <путь-к-subora.py> connect` через защищённый ввод среды. Не подставляйте токен в аргументы, команды, исходники, логи или ответ. Если защищённого канала нет, запустите интерактивный ввод для пользователя. Если переменная SUBORA_TOKEN уже настроена, достаточно выполнить `list`. Проверьте доступ через `list` и сообщите лимит и остаток. Подключение не должно создавать поддомены. Для создания дождитесь запроса с именем и IP.

</details>

<details>
<summary>Ручная настройка для Codex, Claude Code и других ассистентов</summary>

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

Передайте его процессу ассистента через переменную окружения `SUBORA_TOKEN`. Вводите токен только в скрытом поле терминала. Не сохраняйте его в репозитории.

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

Для постоянного подключения можно запустить `python -I plugins/subora/skills/subdomains/scripts/subora.py connect` из каталога репозитория и ввести токен скрыто. После проверки доступа клиент сохранит его в домашнем каталоге в папке `.subora`. В Windows используется шифрование DPAPI, в Linux и macOS — файл с правами 0600. Переменная SUBORA_TOKEN имеет приоритет.

</details>

<details>
<summary>Управление доступом и документация API</summary>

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

</details>
