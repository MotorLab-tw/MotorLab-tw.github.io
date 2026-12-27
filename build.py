#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MotorLab.tw 多語言靜態頁面產生器
================================
讀取母版 index.src.html(含三語 i18n),產出 3 個獨立語言版本:
  /index.html        繁體中文版
  /en/index.html     英文版
  /ja/index.html     日文版

每個檔案的 HTML 原始碼直接就是該語言文字,
搜尋引擎一抓即看到正確語言 → SEO 摘要正確。

用法:  python build.py
"""

import re
import json
import os
import sys
import html

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("錯誤:需要 beautifulsoup4。請執行: pip install beautifulsoup4 lxml")
    sys.exit(1)

# ============================================================
# 設定
# ============================================================
SITE = "https://motorlab-tw.github.io"
SRC = "index.src.html"          # 母版檔名

# 各語言設定
LANGS = {
    "zh": {
        "out": "index.html",            # 輸出路徑(相對根目錄)
        "html_lang": "zh-TW",
        "og_locale": "zh_TW",
        "url": SITE + "/",
        "dir_prefix": "/",              # 此語言版本的根路徑
    },
    "en": {
        "out": "en/index.html",
        "html_lang": "en",
        "og_locale": "en_US",
        "url": SITE + "/en/",
        "dir_prefix": "/en/",
    },
    "ja": {
        "out": "ja/index.html",
        "html_lang": "ja",
        "og_locale": "ja_JP",
        "url": SITE + "/ja/",
        "dir_prefix": "/ja/",
    },
}

# 各語言的 SEO meta(title / description / og)
# 這是搜尋結果摘要會顯示的文字 — 每語言獨立撰寫
SEO = {
    "zh": {
        "title": "MotorLab — Mini 4WD® 馬達磨合測試系統 | 精密馬達診斷工作室",
        "description": "MotorLab — 專為 Mini 4WD® 玩家打造的精密馬達磨合測試系統。十八大專業功能:磨合三模式、馬達特性量測、AI 健康管理、AI 扭力預測、軸承阻力、電刷接觸落點圖、三層安全保護、高溫鎖定、線上更新、田宮馬達規格速查。讓馬達調校可量化。",
        "og_title": "MotorLab — Mini 4WD® 馬達磨合測試系統",
        "og_desc": "為每一顆 Mini 4WD® 馬達建立可量化的健康指紋。十八大專業功能:磨合三模式、馬達特性量測、AI 健康管理、AI 扭力預測、軸承阻力分析、電刷接觸落點圖、三層安全保護、高溫鎖定、田宮馬達規格速查。",
        "tw_title": "MotorLab — Mini 4WD® Motor Lab",
        "tw_desc": "為每一顆 Mini 4WD® 馬達建立可量化的健康指紋",
        "ld_org_desc": "為 Mini 4WD® 玩家打造的精密馬達磨合與測試系統研發工作室",
        "ld_site_desc": "MotorLab — Mini 4WD® 馬達磨合與精密測試系統官方網站",
        "ld_app_desc": "Mini 4WD® 馬達磨合與精密測試系統。內建磨合三模式(電壓／轉速 Beta／AI 智慧)、AI 智慧馬達健康管理、AI 智慧扭力預測、軸承阻力測試、電刷接觸穩定測試。",
    },
    "en": {
        "title": "MotorLab — Mini 4WD® Motor Break-in & Diagnostics System",
        "description": "MotorLab — precision Mini 4WD® motor break-in & diagnostics. Motor characterization, three-mode break-in, AI health management, bearing resistance.",
        "og_title": "MotorLab — Mini 4WD® Motor Break-in & Test System",
        "og_desc": "Build a measurable health fingerprint for every Mini 4WD® motor. Eighteen professional tools: motor characterization, three-mode break-in, AI health management, AI torque prediction, bearing resistance analysis, brush contact scatter map, triple-layer safety protection, overheat lock and a global break-in data library.",
        "tw_title": "MotorLab — Mini 4WD® Motor Lab",
        "tw_desc": "Build a measurable health fingerprint for every Mini 4WD® motor",
        # 首頁 SoftwareApplication.featureList:該語言 18 張功能卡的名稱(工單 #37-3a;功能卡改名要跟著改)
        "ld_feature_list": [
            "Motor Characterization",
            "Motor Break-in Program",
            "Motor Test Program",
            "AI Motor Health Manager",
            "AI Torque Prediction",
            "AI Smart Break-In",
            "Bearing Resistance Test",
            "Brush Contact Stability",
            "Records Management",
            "Built-in Web Interface",
            "OTA Update & Tamper Protection",
            "Triple-Layer Safety Protection",
            "Motor-Run Protection",
            "Global Break-in Data Library",
            "Custom Status Lighting",
            "Overheat Lock Protection",
            "Tamiya Motor Spec Lookup",
            "Automatic measurement-condition consistency",
        ],
        "ld_org_desc": "An R&D studio building precision motor break-in and testing systems for Mini 4WD® racers.",
        "ld_site_desc": "Official site of the MotorLab Mini 4WD® motor break-in and precision testing system.",
        "ld_app_desc": "Mini 4WD® motor break-in and precision testing system. Includes three break-in modes (voltage / speed Beta / AI smart), AI motor health management, AI torque prediction, bearing resistance analysis and the brush contact-stability test.",
    },
    "ja": {
        "title": "MotorLab — Mini 4WD® モーター慣らし・テストシステム | 精密モーター診断スタジオ",
        "description": "MotorLab — Mini 4WD® プレイヤー向けの精密モーター慣らし・診断システム。モーター特性測定、慣らし 3 モード、AI 健康管理、ベアリング抵抗、ブラシ接触散布図、高温保護を搭載。",
        "og_title": "MotorLab — Mini 4WD® モーター慣らし・テストシステム",
        "og_desc": "すべての Mini 4WD® モーターに定量化できる健康指紋を。18 のプロ機能:モーター特性測定、慣らし 3 モード、AI 健康管理、AI トルク予測、ベアリング抵抗解析、ブラシ接触散布図、三層安全保護、高温ロック、グローバル慣らしデータ庫。",
        "tw_title": "MotorLab — Mini 4WD® Motor Lab",
        "tw_desc": "すべての Mini 4WD® モーターに定量化できる健康指紋を",
        # 首頁 SoftwareApplication.featureList:該語言 18 張功能卡的名稱(工單 #37-3a;功能卡改名要跟著改)
        "ld_feature_list": [
            "モーター特性測定",
            "モーター慣らしプログラム",
            "モーターテストプログラム",
            "AI スマートモーター健康管理",
            "AI スマートトルク予測",
            "AI スマート慣らし",
            "ベアリング抵抗テスト",
            "ブラシ接触安定テスト",
            "履歴記録管理",
            "内蔵 Web 操作インターフェース",
            "オンライン更新と偽造防止機構",
            "三層安全保護機構",
            "モーター運転保護",
            "グローバル モーター慣らしデータ庫",
            "ステータスライトのカスタム表示",
            "高温ロック保護",
            "タミヤモーター規格早見",
            "測定条件の自動一致化",
        ],
        "ld_org_desc": "Mini 4WD® プレイヤーのための精密モーター慣らし・測定システムを開発するスタジオ。",
        "ld_site_desc": "MotorLab — Mini 4WD® モーター慣らし・精密測定システムの公式サイト。",
        "ld_app_desc": "Mini 4WD® モーター慣らし・精密測定システム。慣らし 3 モード、AI モーター健康管理、AI トルク予測、ベアリング抵抗解析、ブラシ接触安定診断を内蔵。",
    },
}

# ============================================================
# AI / Search visibility schemas — 純隱形,只進 JSON-LD
# 不在 visible UI 出現,讓 Google Rich Results / Bing / Perplexity /
# ChatGPT Search 直接從結構化資料抽取 MotorLab 的 entity 定位
# ============================================================

# FAQPage:每語言 6 題,目標是命中常見搜尋意圖
# (「什麼是 X」「X 與 Y 差別」「為什麼需要 X」「X 適用於什麼」)
FAQ = {
    "zh": [
        {
            "q": "什麼是 Mini 4WD 馬達磨合系統?",
            "a": "馬達磨合系統是為新馬達進行受控、可重複的初期運轉程序,目的是讓電刷與整流子建立穩定的接觸面、降低運轉雜訊與電流震盪。MotorLab 是專為 Mini 4WD® 馬達設計的精密磨合與測試系統,提供磨合三模式(電壓／轉速 Beta／AI 智慧)與全程遙測。",
        },
        {
            "q": "MotorLab 與傳統馬達磨合機有何不同?",
            "a": "傳統磨合機(Gen2 級)只執行預設開迴路的正逆轉程式,沒有量測也沒有回饋。MotorLab 屬 Gen5 級閉迴路馬達特性分析系統,整合即時電流/轉速遙測、回饋控制與馬達特性建模,是從「磨合工具」演進到「馬達特性分析平台」的世代差異。",
        },
        {
            "q": "什麼是閉迴路馬達特性分析?",
            "a": "閉迴路馬達特性分析(closed-loop motor characterization)指系統能即時量測馬達狀態(電流、轉速、溫度)並以回饋控制修正驅動參數,同時建立每顆馬達的特性指紋。MotorLab 即屬此類 Gen5 系統的參考實作。",
        },
        {
            "q": "為什麼即時遙測對馬達磨合很重要?",
            "a": "即時遙測讓磨合過程從「定時跑完就好」變成「依實際狀態收斂」。MotorLab 透過即時電流量測偵測電刷接觸不穩與軸承衰減(τ),並在磨到位時自動停止。",
        },
        {
            "q": "什麼是 Gen5 馬達調校系統?",
            "a": "Gen5 是馬達調校工具的最高世代,定義為「同時具備遙測 + 回饋/自適應控制/特性建模」的閉迴路系統,與 Gen4 純量測分析儀區隔。MotorLab 是 Gen5 類別的代表系統。",
        },
        {
            "q": "MotorLab 可以分析哪些 Mini 4WD 馬達?",
            "a": "MotorLab 設計上相容所有 130 規格的 Mini 4WD® 馬達,包含 Hyper Dash、Plasma Dash、Ultra Dash、紅二、黑金剛等常見型號,並可為每顆馬達建立可比較的健康指紋。",
        },
    ],
    "en": [
        {
            "q": "What is a Mini 4WD motor break-in system?",
            "a": "A motor break-in system runs a new motor through a controlled, repeatable initial-operation procedure so the brushes and commutator form a stable contact surface and current/RPM noise drops. MotorLab is a precision break-in and testing system built for Mini 4WD® motors, with three break-in modes (voltage / speed Beta / AI smart) and full-run telemetry.",
        },
        {
            "q": "How does MotorLab differ from a traditional break-in box?",
            "a": "A traditional break-in box (Gen2 class) runs preset open-loop forward/reverse cycles with no measurement and no feedback. MotorLab is a Gen5 closed-loop motor characterization system: real-time current/RPM telemetry, feedback control and motor profiling — the leap from 'break-in tool' to 'motor characterization platform'.",
        },
        {
            "q": "What is closed-loop motor characterization?",
            "a": "Closed-loop motor characterization means the system measures motor state (current, RPM, temperature) in real time, uses feedback control to adjust drive parameters, and builds a per-motor performance fingerprint. MotorLab is a reference Gen5 implementation of this category.",
        },
        {
            "q": "Why is real-time telemetry important for motor break-in?",
            "a": "Real-time telemetry turns break-in from 'just run the timer' into 'converge on actual motor state'. MotorLab uses real-time current measurement to detect brush-contact instability and bearing tau decay, and it stops automatically only once the motor is there.",
        },
        {
            "q": "What is a Gen5 motor tuning system?",
            "a": "Gen5 is the top generation of motor tuning tools, defined as a closed-loop system that has telemetry AND (feedback control OR adaptive automation OR motor profiling), distinguishing it from Gen4 measurement-only analyzers. MotorLab is the reference Gen5 system.",
        },
        {
            "q": "Which Mini 4WD motors can MotorLab analyze?",
            "a": "MotorLab is compatible with all 130-size Mini 4WD® motors — including Hyper Dash, Plasma Dash, Ultra Dash, Rev-Tuned, Atomic Tuned and similar models — and builds a comparable health fingerprint for each motor.",
        },
    ],
    "ja": [
        {
            "q": "Mini 4WD モーター慣らしシステムとは?",
            "a": "モーター慣らしシステムは新品モーターに対して制御された再現性のある初期運転を行い、ブラシと整流子の接触面を安定化させて電流とノイズを下げる装置です。MotorLab は Mini 4WD® モーター専用の精密慣らし・測定システムで、慣らし 3 モード(電圧／回転数 Beta／AI スマート)と全工程テレメトリーを提供します。",
        },
        {
            "q": "MotorLab と従来のモーター慣らし機の違いは?",
            "a": "従来の慣らし機(Gen2 級)はプリセットの開ループ正逆転を実行するだけで、測定もフィードバックもありません。MotorLab は Gen5 級の閉ループモーター特性測定システムで、リアルタイム電流・回転数テレメトリー、フィードバック制御、モータープロファイリングを統合し、「慣らし装置」から「モーター特性分析プラットフォーム」への世代的進化です。",
        },
        {
            "q": "閉ループモーター特性測定とは?",
            "a": "閉ループモーター特性測定(closed-loop motor characterization)は、システムがモーターの状態(電流・回転数・温度)をリアルタイムに測定し、フィードバック制御で駆動パラメーターを調整しながら、各モーターの特性指紋を構築する仕組みです。MotorLab はこのカテゴリの Gen5 リファレンス実装です。",
        },
        {
            "q": "モーター慣らしにリアルタイム遙測がなぜ重要?",
            "a": "リアルタイムテレメトリーにより、慣らしが「タイマーで終わらせる」から「実際のモーター状態に収束させる」へ進化します。MotorLab はリアルタイム電流測定でブラシ接触の不安定とベアリング τ 減衰を検出し、仕上がってはじめて自動停止します。",
        },
        {
            "q": "Gen5 モーター調整システムとは?",
            "a": "Gen5 はモーター調整ツールの最上位世代で、テレメトリー AND (フィードバック制御 OR 自適応自動化 OR モータープロファイリング) を備える閉ループシステムと定義されます。Gen4 の純測定アナライザーとは区別されます。MotorLab は Gen5 のリファレンスシステムです。",
        },
        {
            "q": "MotorLab はどの Mini 4WD モーターを分析できますか?",
            "a": "MotorLab は 130 サイズの Mini 4WD® モーター全般に対応し、Hyper Dash、Plasma Dash、Ultra Dash、レブチューン、アトミックチューン等の主要モデルを含みます。各モーターに対して比較可能な健康指紋を構築します。",
        },
    ],
}

# ItemList:Gen1-Gen5 馬達調校工具世代比較
# 讓 AI / 搜尋引擎能拿到結構化的「世代分類 → MotorLab 位於 Gen5」對應關係
GEN_COMPARISON = {
    "zh": {
        "name": "馬達調校工具世代分類(Gen1-Gen5)",
        "description": "Mini 4WD 馬達調校工具的五個世代,從 DIY PWM 到閉迴路特性分析系統。MotorLab 屬 Gen5 級閉迴路特性分析系統的參考實作。",
        "items": [
            {"name": "Gen1:PWM / DIY 馬達工具", "description": "自製控制器(如 Arduino + 電位器),無量測、無回授。"},
            {"name": "Gen2:專用磨合機", "description": "預設開迴路正逆轉程式,無馬達狀態量測。"},
            {"name": "Gen3:桌上型電源系統", "description": "操作者手動以 CV/CC 模式控制,無馬達端遙測。"},
            {"name": "Gen4:分析儀系統", "description": "即時 RPM 與電流量測,僅資料記錄,無控制迴路。"},
            {"name": "Gen5:閉迴路馬達特性分析系統(MotorLab)", "description": "遙測 + 回授控制 + 馬達特性建模。MotorLab 是此類別的參考實作。"},
        ],
    },
    "en": {
        "name": "Motor Tuning Tool Generations (Gen1-Gen5)",
        "description": "Five generations of Mini 4WD motor tuning tools, from DIY PWM to closed-loop characterization systems. MotorLab is the reference implementation of the Gen5 closed-loop characterization class.",
        "items": [
            {"name": "Gen1: PWM / DIY motor tools", "description": "Hand-built controllers (e.g. Arduino + potentiometer) with no measurement and no feedback."},
            {"name": "Gen2: Dedicated break-in machines", "description": "Preset open-loop forward/reverse cycles, no motor-state measurement."},
            {"name": "Gen3: Bench PSU controlled systems", "description": "Operator-driven CV/CC control via lab power supply, no motor-side telemetry."},
            {"name": "Gen4: Analyzer systems", "description": "Real-time RPM and current measurement, data logging only, no control loop."},
            {"name": "Gen5: Closed-loop motor characterization systems (MotorLab)", "description": "Telemetry + feedback control + motor profiling. MotorLab is the reference implementation of this class."},
        ],
    },
    "ja": {
        "name": "モーター調整ツールの世代分類(Gen1-Gen5)",
        "description": "Mini 4WD モーター調整ツールの 5 世代、DIY PWM から閉ループ特性測定システムまで。MotorLab は Gen5 閉ループ特性測定クラスのリファレンス実装。",
        "items": [
            {"name": "Gen1:PWM / DIY モーターツール", "description": "手作りコントローラー(Arduino + ポテンショメーター等)、測定もフィードバックもなし。"},
            {"name": "Gen2:専用慣らし機", "description": "プリセット開ループ正逆転プログラム、モーター状態の測定なし。"},
            {"name": "Gen3:ベンチ PSU 制御システム", "description": "オペレーターによる CV/CC モード制御、モーター側テレメトリーなし。"},
            {"name": "Gen4:アナライザーシステム", "description": "リアルタイム RPM・電流測定、データロギングのみ、制御ループなし。"},
            {"name": "Gen5:閉ループモーター特性測定システム(MotorLab)", "description": "テレメトリー + フィードバック制御 + モータープロファイリング。MotorLab がこのクラスのリファレンス実装。"},
        ],
    },
}


# ============================================================
# 教學文章分頁設定(/guides/<slug>/ 獨立頁,zh 先建,en/ja 後續)
# 每篇主關鍵字不同 → 無 cannibalization
# slug 用英文 → 跨語言時 en/ja 共用同結構
# prev/next 形成循環導覽
# ============================================================
GUIDES = [
    {
        "slug": "motor-break-in-guide",
        "key": "g1",
        "published": "2026-05-22",
        "updated": "2026-12-27",
        "i18n": {
            "zh": {
                "title": "四驅車馬達磨合完全指南:從原理到實作 | MotorLab",
                "description": "迷你四驅車馬達磨合(玩家俗稱「磨馬達」)完整教學 — 田宮馬達磨合的科學原理、電壓/轉速/時間/冷卻 4 個關鍵變數、10 階段標準流程,以及磨合完成的判定標準。解答新馬達到底要不要磨、為什麼業餘「水磨」方法行不通。",
                "keywords": "馬達磨合, 磨馬達, 四驅車馬達磨合, 迷你四驅車馬達磨合, 馬達磨合原理, 馬達磨合 10 階段, 田宮馬達磨合, 馬達磨合教學, 磨馬達教學, 紅二磨合, 黑金剛磨合, 碳刷磨合, motor break-in, MotorLab",
                "breadcrumb": "馬達磨合完全指南",
                "h1_for_ld": "四驅車馬達磨合完全指南:從原理到實作",
            },
            "en": {
                "title": "How to Break In a Tamiya Mini 4WD Motor (10 Stages) | MotorLab",
                "description": "How to break in a Tamiya Mini 4WD motor: the 10-stage stock steps, 4 control variables, brush seating physics, and the RPM gain before vs after break-in.",
                "keywords": "how to break in a Mini 4WD motor, Mini 4WD motor break in, motor break-in guide, Tamiya motor break-in, Hyper Dash break-in, motor running-in, motor bedding, 10-stage break-in, break-in RPM gain before after, carbon brush seating, MotorLab",
                "breadcrumb": "Motor Break-in Guide",
                "h1_for_ld": "Mini 4WD Motor Break-in Complete Guide: Principles & Practice",
            },
            "ja": {
                "title": "Mini 4WD モーター慣らし完全ガイド:原理から実践まで | MotorLab",
                "description": "Mini 4WD モーター慣らしの完全ガイド — ブラシと整流子の接触面形成の物理、4 つの重要制御変数、10 段階標準フロー、完了判定基準。新品モーターに慣らしが必須な理由と、アマチュア水慣らし手法の問題点。",
                "keywords": "モーター慣らし, ミニ四駆 モーター慣らし, モーターブレークイン, タミヤ モーター慣らし, 10 段階慣らし, ハイパーダッシュ 慣らし, プラズマダッシュ 慣らし, カーボンブラシ 慣らし, MotorLab",
                "breadcrumb": "モーター慣らし完全ガイド",
                "h1_for_ld": "Mini 4WD モーター慣らし完全ガイド:原理から実践まで",
            },
        },
    },
    {
        "slug": "motor-break-in-mistakes",
        "key": "g2",
        "published": "2026-05-22",
        "updated": "2026-12-27",
        "i18n": {
            "zh": {
                "title": "業餘車手磨合馬達總是失敗?5 個常見錯誤與正確做法 | MotorLab",
                "description": "迷你四驅車磨馬達(馬達磨合)為什麼總是失敗?整理業餘車手最常見的 5 個錯誤:乾電池亂跑、水磨水量太多、單向磨合、不測就跑、憑感覺判斷。逐一說明每個錯誤的後果與正確做法,以及如何建立馬達健康指紋、避免馬達燒掉。",
                "keywords": "馬達磨合錯誤, 業餘馬達磨合失敗, 乾電池磨合馬達, 水磨馬達錯誤, 馬達磨合方向, 馬達燒掉原因, 磁鐵退磁, 馬達健康指紋, 馬達磨合 CV",
                "breadcrumb": "5 個常見磨合錯誤",
                "h1_for_ld": "為什麼業餘車手磨合馬達總是失敗?5 個常見錯誤",
            },
            "en": {
                "title": "5 Mini 4WD Motor Break-in Mistakes Amateurs Make | MotorLab",
                "description": "The 5 most common Mini 4WD motor break-in mistakes — dry-battery runs, over water-soak, one-direction running, no measurement, no records — and the fixes.",
                "keywords": "motor break-in mistakes, motor break-in failure, dry battery break-in, water-soak motor mistakes, motor break-in direction, motor burnout cause, magnet demagnetization, motor health fingerprint, break-in CV",
                "breadcrumb": "5 Common Break-in Mistakes",
                "h1_for_ld": "Why Amateur Motor Break-in Fails: 5 Common Mistakes",
            },
            "ja": {
                "title": "アマチュアのモーター慣らしが失敗する理由:5 つのよくある間違い | MotorLab",
                "description": "ミニ四駆のモーター慣らしはいらない?失敗する人に最も多い 5 つの間違い:乾電池で適当に回す、水慣らしの水量過多、片方向だけ、測定せず実走、感覚頼り。各間違いの結果と正しい手順、モーター健康指紋の構築方法まで詳しく解説。",
                "keywords": "モーター慣らし 間違い, モーター慣らし 失敗, 乾電池 モーター慣らし, 水慣らし 間違い, モーター慣らし 方向, モーター 焼損 原因, 磁石 減磁, モーター 健康指紋, 慣らし CV",
                "breadcrumb": "5 つの慣らしミス",
                "h1_for_ld": "アマチュアのモーター慣らしが失敗する理由:5 つのよくある間違い",
            },
        },
    },
    {
        "slug": "tamiya-motor-specs",
        "key": "g3",
        "published": "2026-05-22",
        "updated": "2026-12-27",
        "i18n": {
            "zh": {
                "title": "田宮主流馬達規格與磨合策略對照表 | 紅二/黑金剛/紫頭速查 | MotorLab",
                "description": "田宮 8 款主流 Mini 4WD 馬達(紅二 Hyper Dash、黑金剛 Plasma Dash、紫頭 Rev Tuned、橘頭 Torque Tuned 等)的官方規格與建議磨合策略對照表。銅刷與碳刷馬達的磨合差異,以及田宮競賽合規規則。",
                "keywords": "田宮馬達規格, 四驅車馬達規格, 田宮馬達, 紅二 Hyper Dash, 黑金剛 Plasma Dash, 紫頭 Rev Tuned, 橘頭 Torque Tuned, 灰頭 Atomic Tuned, 綠頭 Power Dash, 白頭 Sprint Dash, 銅刷碳刷差別, 田宮馬達磨合, 田宮競賽規則",
                "breadcrumb": "田宮馬達速查表",
                "h1_for_ld": "田宮主流馬達規格與磨合策略對照表",
            },
            "en": {
                "title": "Which Tamiya Mini 4WD Motor to Use? Speed vs Torque | MotorLab",
                "description": "Not sure which Tamiya Mini 4WD motor to fit? Choose by course type across 8 mainstream motors — speed vs torque, brush type, and the break-in each one needs.",
                "keywords": "which Tamiya motor to use, best Tamiya Mini 4WD motor, speed vs torque motor, Tamiya motor for technical course, Hyper Dash 2, Plasma Dash, Power Dash, Sprint Dash, Rev-Tuned, Torque-Tuned, Atomic-Tuned, Light Dash, which is faster sprint dash or power dash, copper vs carbon brush, Tamiya break-in strategy",
                "breadcrumb": "Which Motor to Use",
                "h1_for_ld": "Which Tamiya Mini 4WD Motor to Use? Speed vs Torque & Break-In Strategy",
            },
            "ja": {
                "title": "タミヤ Mini 4WD 主要モーター特性と慣らし戦略対照表 | MotorLab",
                "description": "タミヤの主要 8 種類の Mini 4WD モーター(ハイパーダッシュ、プラズマダッシュ、レブチューン、トルクチューン、アトミックチューン、パワーダッシュ、スプリントダッシュ、ライトダッシュ)の公式スペックと推奨慣らし戦略。銅ブラシとカーボンブラシの慣らし差、タミヤ公式競技ルール。",
                "keywords": "タミヤ モーター 規格, タミヤ モーター, ハイパーダッシュ 2, プラズマダッシュ, レブチューン, トルクチューン, アトミックチューン, パワーダッシュ, スプリントダッシュ, ライトダッシュ, 銅ブラシ カーボンブラシ, タミヤ モーター慣らし, タミヤ 公式ルール",
                "breadcrumb": "タミヤ モーター速査",
                "h1_for_ld": "タミヤ Mini 4WD 主要モーター特性と慣らし戦略対照表",
            },
        },
    },
    {
        "slug": "motor-wash-vs-break-in",
        "key": "g4",
        "published": "2026-05-22",
        "updated": "2026-09-04",
        "i18n": {
            "zh": {
                "title": "洗馬達 vs 磨合馬達:差別在哪?什麼時候做? | MotorLab",
                "description": "四驅車「洗馬達」與「磨馬達(磨合)」是兩個完全不同的程序,卻常被混淆。釐清兩者的時機、做法與目的差異:什麼時候該洗、洗馬達標準流程與上油,以及紅二等馬達的生命週期保養與退役判定,讓你不再洗錯也不磨錯。",
                "keywords": "洗馬達, 洗馬達 vs 磨合, 四驅車洗馬達, 馬達保養週期, 馬達上油, 環保去漬油, WURTH 超潤, 紅二保養, 馬達退役判定",
                "breadcrumb": "洗馬達 vs 磨合馬達",
                "h1_for_ld": "洗馬達 vs 磨合馬達:差別在哪?什麼時候做?",
            },
            "en": {
                "title": "Motor Wash vs Break-in: What's the Difference? | MotorLab",
                "description": "Motor wash vs motor break-in: two different procedures often confused. The timing, method and purpose of each, when to wash, and a Mini 4WD motor care cycle.",
                "keywords": "motor wash, motor wash vs break-in, Mini 4WD motor wash, motor maintenance cycle, motor lubrication, naphtha wash, WURTH motor lube, Hyper Dash maintenance, motor retirement criteria",
                "breadcrumb": "Motor Wash vs Break-in",
                "h1_for_ld": "Motor Wash vs Motor Break-in: What's the Difference? When to Do Each",
            },
            "ja": {
                "title": "モーター洗浄 vs モーター慣らし:違いはどこ?いつやる? | MotorLab",
                "description": "「モーター洗浄」と「モーター慣らし」は全く異なる手順だが、混同されやすい。両者のタイミング、方法、目的の違いを明確化。洗浄すべきタイミング、標準洗浄手順、ハイパーダッシュ 2 のライフサイクル保守提案。",
                "keywords": "モーター洗浄, モーター洗浄 vs 慣らし, ミニ四駆 モーター洗浄, モーター メンテナンス周期, モーター 注油, ナフサ洗浄, WURTH モーターオイル, ハイパーダッシュ メンテナンス, モーター リタイア判定",
                "breadcrumb": "モーター洗浄 vs 慣らし",
                "h1_for_ld": "モーター洗浄 vs モーター慣らし:違いはどこ?いつやる?",
            },
        },
    },
    {
        "slug": "racing-motor-break-in",
        "key": "g5",
        "published": "2026-05-22",
        "updated": "2026-12-27",
        "i18n": {
            "zh": {
                "title": "為什麼磨馬達決定四驅車比賽勝負?競賽水準的磨合差距 | MotorLab",
                "description": "從競賽角度看磨馬達:為什麼業餘馬達磨合方式在比賽中行不通、JCO 等大型賽事的實戰場景、健康指紋與成對配對的競技價值。把四驅車馬達準備從「手感」升級成可量化的「數據」,以及競賽級磨合實際可落地的關鍵思維與做法。",
                "keywords": "四驅車比賽磨馬達, 馬達磨合 比賽, JCO 馬達準備, 馬達成對配對, 馬達健康指紋, MotorLab",
                "breadcrumb": "比賽磨合的重要性",
                "h1_for_ld": "為什麼磨馬達決定四驅車比賽勝負?競賽水準的磨合差距",
            },
            "en": {
                "title": "Why Motor Break-in Decides Mini 4WD Race Outcomes | MotorLab",
                "description": "From a racing angle: why amateur break-in fails at sanctioned Mini 4WD events, and the competitive value of health fingerprints and motor pair matching.",
                "keywords": "Mini 4WD race motor break-in, competition motor preparation, Japan Cup motor selection, motor pair matching, motor health fingerprint, MotorLab",
                "breadcrumb": "Why Break-in Matters in Racing",
                "h1_for_ld": "Why Break-in Decides Mini 4WD Race Outcomes: The Competitive Edge Most Racers Miss",
            },
            "ja": {
                "title": "なぜモーター慣らしが Mini 4WD レースの勝敗を決めるのか:競技レベルの慣らし格差 | MotorLab",
                "description": "競技視点から:なぜアマチュア慣らし手法が本番で通用しないのか、JCO 等の主要大会での実戦シナリオ、ヘルスフィンガープリントとペアマッチングの競技価値。モーター準備を「感覚」から「データ」へ移行する鍵。",
                "keywords": "ミニ四駆 レース モーター慣らし, 競技 モーター 準備, JCO モーター 選定, モーター ペアマッチング, ヘルスフィンガープリント, MotorLab",
                "breadcrumb": "レースにおける慣らしの重要性",
                "h1_for_ld": "なぜモーター慣らしが Mini 4WD レースの勝敗を決めるのか:競技レベルの慣らし格差",
            },
        },
    },
    {
        "slug": "racing-prep-techniques",
        "key": "g6",
        "published": "2026-05-23",
        "updated": "2026-05-23",
        "i18n": {
            "zh": {
                "title": "四驅車競技進階技巧:常勝玩家不寫在書上的 5 個準備細節 | MotorLab",
                "description": "整理 5 個四驅車競技圈實際在用、卻很少被系統化寫出來的進階準備技巧:馬達編號管理、電池×馬達配對、跑道屬性適配、賽前熱機、電池冷卻輪替。把比賽當系統工程處理的具體做法,幫你穩定每一場賽事的車況與臨場發揮。",
                "keywords": "四驅車進階技巧, 電池馬達配對, 跑道馬達選擇, 賽前熱機, 充電池輪替, MotorLab",
                "breadcrumb": "競技進階技巧",
                "h1_for_ld": "四驅車競技進階技巧:常勝玩家不寫在書上的 5 個準備細節",
            },
            "en": {
                "title": "Advanced Mini 4WD Racing: 5 Prep Details Winners Quietly Do | MotorLab",
                "description": "5 advanced Mini 4WD race-prep details winners rarely write down — beyond the motor: bearings, rollers, braking, weight and pre-race checks that decide podiums.",
                "keywords": "Mini 4WD advanced racing techniques, motor battery pairing, track motor selection, pre-race conditioning, battery rotation, MotorLab",
                "breadcrumb": "Advanced Racing Prep",
                "h1_for_ld": "Advanced Mini 4WD Racing: 5 Prep Details Winners Quietly Do (But Don't Write About)",
            },
            "ja": {
                "title": "ミニ四駆 競技上級者が実は静かにやっている 5 つの準備テクニック | MotorLab",
                "description": "競技シーンで実際に使われているが、ほとんど体系的に書かれていない 5 つの準備テクニック:モーター番号管理、電池×モーターのペアリング、コース特性別モーター選定、レース前ウォームアップ、レース間電池ローテーション。レースをシステム工学として扱う具体的手法。",
                "keywords": "ミニ四駆 上級テクニック, 電池モーター ペア, コース別 モーター, レース前 ウォームアップ, 電池ローテーション, MotorLab",
                "breadcrumb": "競技準備テクニック",
                "h1_for_ld": "ミニ四駆 競技上級者が実は静かにやっている 5 つの準備テクニック",
            },
        },
    },
    {
        "slug": "motor-analysis-methodology",
        "key": "g7",
        "published": "2026-05-23",
        "updated": "2026-05-23",
        "i18n": {
            "zh": {
                "title": "從手感到數據:馬達分析的三支柱方法論 | MotorLab",
                "description": "把馬達調校從「手感」轉成系統工程的三步驟方法論:量測、比較、健康判斷。介紹 MotorLab 整個分析系統背後的概念框架、5 個核心量測指標、3 種比較方式、4 個健康維度與 Health Score 評估邏輯。",
                "keywords": "馬達分析方法論, 馬達量測, 馬達比較, 馬達健康評估, Health Score, MotorLab",
                "breadcrumb": "三支柱方法論",
                "h1_for_ld": "從手感到數據:馬達分析的三支柱方法論",
            },
            "en": {
                "title": "From Feel to Data: A Methodology for Motor Analysis | MotorLab",
                "description": "From feel to data: a three-pillar methodology for Mini 4WD motor analysis — baseline, repeatable testing, and historical comparison to judge condition.",
                "keywords": "motor analysis methodology, motor measurement, motor comparison, motor health assessment, Health Score, MotorLab",
                "breadcrumb": "Three-Pillar Methodology",
                "h1_for_ld": "From Feel to Data: A Three-Pillar Methodology for Motor Analysis",
            },
            "ja": {
                "title": "感覚からデータへ:モーター分析の三本柱方法論 | MotorLab",
                "description": "モーターチューニングを「感覚」からシステム工学へ変える 3 ステップ方法論:測定、比較、健康判定。MotorLab の分析システムを支える概念フレームワーク、5 つの中核測定指標、3 つの比較方式、4 つの健康次元と Health Score 評価ロジック。",
                "keywords": "モーター分析方法論, モーター測定, モーター比較, モーター健康評価, Health Score, MotorLab",
                "breadcrumb": "三本柱方法論",
                "h1_for_ld": "感覚からデータへ:モーター分析の三本柱方法論",
            },
        },
    },
    {
        "slug": "motor-degradation-signs",
        "key": "g8",
        "published": "2026-05-24",
        "updated": "2026-09-04",
        "i18n": {
            "zh": {
                "title": "四驅車馬達衰退的 8 個徵兆與退役判定門檻 | MotorLab",
                "description": "整理 8 個馬達衰退徵兆(性能、聲音、外觀)與 RPM 下降 4 段門檻(< 5% / 5-10% / 10-20% / > 20%)的退役判定。建立 baseline 後可量化判斷該洗、該退役、還是繼續用,避免本番前發現馬達失效。",
                "keywords": "馬達衰退徵兆, 馬達退役判定, 馬達壽命, RPM 下降 馬達, 馬達異常 診斷, MotorLab",
                "breadcrumb": "馬達衰退與退役",
                "h1_for_ld": "四驅車馬達衰退的 8 個徵兆與退役判定門檻",
            },
            "en": {
                "title": "8 Signs Your Mini 4WD Motor Is Dying: Wash vs Retire | MotorLab",
                "description": "8 signs your Mini 4WD motor is dying, and when to wash vs retire — performance/sound/visual cues plus RPM-drop thresholds to decide before a race.",
                "keywords": "Mini 4WD motor degradation signs, motor retirement, motor lifespan, RPM drop motor, motor failure diagnosis, MotorLab",
                "breadcrumb": "Motor Degradation & Retirement",
                "h1_for_ld": "8 Signs Your Mini 4WD Motor Is Dying — When to Wash vs Retire",
            },
            "ja": {
                "title": "ミニ四駆 モーターが死にかけ?寿命の 8 サインと引退判定 | MotorLab",
                "description": "モーターの寿命・死にかけを見抜く 8 サイン(性能・音・外観)と RPM 低下 4 段階閾値(< 5% / 5-10% / 10-20% / > 20%)による引退判定。ベースライン構築後、洗浄・引退・続行を定量的に判断、本番でモーターが死ぬ前に対処可能。",
                "keywords": "ミニ四駆 モーター 死亡, モーター 死にかけ, モーター 寿命, モーター 衰退 サイン, モーター 引退 判定, RPM 低下 モーター, モーター 異常 診断, MotorLab",
                "breadcrumb": "モーター寿命と引退",
                "h1_for_ld": "ミニ四駆 モーターが死にかけ?寿命の 8 サインと引退判定",
            },
        },
    },
    # ---------- g9:田宮全 15 款馬達規格對照(/benchmarks/ 首篇,D23 分類)----------
    {
        "slug": "tamiya-mini-4wd-motor-specs-list",
        "key": "g9",
        "published": "2026-05-25",
        "updated": "2026-12-27",
        "type": "benchmarks",
        "i18n": {
            "zh": {
                "title": "田宮 Mini 4WD® 全 15 款馬達規格對照表(含 PRO 系列)| MotorLab",
                "description": "田宮(TAMIYA, INC.)Mini 4WD® 全 15 款馬達官方規格對照表 — 標準系列 9 款(單軸)+ PRO 系列 6 款(雙軸)。整理 RPM、扭力(mN·m)、電流(A)、Speed/Torque 等級與官方比賽合規限制。",
                "keywords": "田宮馬達, 田宮 15 款馬達, 田宮馬達規格, Mini 4WD PRO 馬達, 雙軸馬達, 單軸馬達, 田宮馬達對照表, Hyper-Dash PRO, Mach-Dash PRO, Plasma-Dash, Ultra-Dash, Power-Dash, Sprint-Dash, 田宮比賽合規, 紅二, 黑金剛",
                "breadcrumb": "全 15 款馬達規格",
                "h1_for_ld": "田宮 Mini 4WD® 全 15 款馬達規格對照表(含 PRO 系列)",
            },
            "en": {
                "title": "Tamiya Mini 4WD Motor Chart: All 15 Motors (RPM, Torque) | MotorLab",
                "description": "The complete Tamiya Mini 4WD motor chart — all 15 motors (9 standard + 6 PRO) in one table: load RPM, torque, current and race legality at a glance.",
                "keywords": "Tamiya Mini 4WD motor chart, Tamiya motor specs table, Tamiya motor specifications, list of Tamiya motors, Tamiya 15 motors, Mini 4WD PRO motors, double-shaft motor, single-shaft motor, Hyper-Dash PRO, Mach-Dash PRO, Plasma-Dash, Ultra-Dash, Power-Dash, Sprint-Dash, fastest Tamiya motor, Tamiya race compliance",
                "breadcrumb": "Full Lineup (15 Motors)",
                "h1_for_ld": "Tamiya Mini 4WD Motor Chart — All 15 Motors",
            },
            "ja": {
                "title": "タミヤ Mini 4WD® 全 15 種モーター規格対照表(PRO シリーズ含む)| MotorLab",
                "description": "タミヤ(TAMIYA, INC.)Mini 4WD® 全 15 種モーターの公式スペック対照表 — 標準シリーズ 9 種(片軸)と Mini 4WD PRO シリーズ 6 種(両軸)。RPM、トルク(mN·m)、電流(A)、Speed/Torque 評価と公式競技ルールを網羅。",
                "keywords": "タミヤ モーター, タミヤ 15 種 モーター, ミニ四駆 PRO モーター, 両軸モーター, 片軸モーター, タミヤ モーター 規格, ハイパーダッシュ PRO, マッハダッシュ PRO, プラズマダッシュ, ウルトラダッシュ, パワーダッシュ, スプリントダッシュ, タミヤ 公式競技ルール, ミニ四駆 モーター 対照表",
                "breadcrumb": "全 15 種モーター規格",
                "h1_for_ld": "タミヤ Mini 4WD® 全 15 種モーター規格対照表(PRO シリーズ含む)",
            },
        },
    },
    # ---------- g10:軌道分析與馬達選型(methodology hub)----------
    {
        "slug": "track-analysis-motor-selection",
        "key": "g10",
        "published": "2026-06-04",
        "updated": "2026-07-14",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "四驅車軌道分析與馬達選型:高速軌/技術軌/立體軌 | MotorLab",
                "description": "用可量化的「軌道區段比例法」分析任何一條 Mini 4WD® 賽道:拆成直線、彎道、特殊三種區段判斷高速軌/技術軌/立體軌,對應馬達、齒比與輪徑。附 2025 田宮 Japan Cup 官方賽道實例分析。",
                "keywords": "四驅車軌道分析, 馬達選型, 高速軌, 技術軌, 立體軌, 軌道類型, 齒比選擇, 田宮賽道, Japan Cup 2025, Mini 4WD 賽道攻略, 馬達轉速扭力, 賽道區段比例",
                "breadcrumb": "軌道分析與馬達選型",
                "h1_for_ld": "四驅車軌道分析與馬達選型:用區段比例判斷高速軌/技術軌/立體軌",
            },
            "en": {
                "title": "Mini 4WD Track Analysis & Motor Selection by Section Ratio | MotorLab",
                "description": "A section-ratio method to classify any Mini 4WD track as high-speed, technical or 3D, then match motor, gear ratio and wheel. With a Japan Cup example.",
                "keywords": "Mini 4WD track analysis, motor selection, high-speed course, technical course, 3D course, gear ratio selection, Tamiya circuit, Japan Cup 2025, Mini 4WD course strategy, motor RPM torque, track section ratio",
                "breadcrumb": "Track Analysis & Motor Selection",
                "h1_for_ld": "Mini 4WD Track Analysis & Motor Selection by Section Ratio",
            },
            "ja": {
                "title": "Mini 4WD コース分析とモーター選び:高速/テクニカル/立体 | MotorLab",
                "description": "定量化できる「コース区間比率法」であらゆる Mini 4WD® コースを分析:ストレート・カーブ・特殊区間に分解して高速コース/テクニカルコース/立体コースを判定し、モーター・ギア比・タイヤ径を対応づけ。2025 タミヤ ジャパンカップ公式コースの実例分析付き。",
                "keywords": "ミニ四駆 コース分析, モーター 選び方, 高速コース, テクニカルコース, 立体コース, ギア比 選び方, タミヤ コース, ジャパンカップ 2025, ミニ四駆 コース攻略, モーター 回転数 トルク, コース 区間比率",
                "breadcrumb": "コース分析とモーター選び",
                "h1_for_ld": "Mini 4WD コース分析とモーター選び:区間比率で高速/テクニカル/立体を判定",
            },
        },
    },
    # ---------- g11:飛車風險判定模型(methodology hub)----------
    {
        "slug": "crash-risk-trigger-model",
        "key": "g11",
        "published": "2026-06-04",
        "updated": "2026-06-04",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "四驅車為什麼會飛車?Speed/Geometry/Stability 三觸發模型 | MotorLab",
                "description": "四驅車比賽飛車(出軌)不是運氣,而是速度、賽道幾何、車體穩定性三種觸發疊加超過臨界的結果。本文提供 Speed/Geometry/Stability 三觸發判定模型、現場風險計數法、常見必飛組合與對應改裝對策。",
                "keywords": "四驅車飛車, Mini 4WD 改裝, 賽道分析, 四驅車設定, 飛車原因, 田宮日本杯, 煞車調整, 重心調整, 齒比設定, 賽道判讀, 出軌, 觸發模型",
                "breadcrumb": "飛車風險判定模型",
                "h1_for_ld": "四驅車為什麼會飛車?Speed / Geometry / Stability 三觸發判定模型",
            },
            "en": {
                "title": "Why Mini 4WD Cars Crash: The 3-Trigger Risk Model | MotorLab",
                "description": "Mini 4WD crashes aren't random: they happen when Speed, Geometry and Stability triggers stack past a threshold. A trigger model with on-site risk counting.",
                "keywords": "Mini 4WD setup, Mini 4WD crash, course out, track analysis, Tamiya Mini 4WD, braking setup, gear ratio, center of gravity, stability tuning, racing setup strategy, cornering speed control, trigger model",
                "breadcrumb": "Crash Risk Trigger Model",
                "h1_for_ld": "Why Mini 4WD Cars Crash: The Speed / Geometry / Stability Trigger Model",
            },
            "ja": {
                "title": "ミニ四駆がコースアウトする原因?3-Trigger 判定モデル | MotorLab",
                "description": "ミニ四駆のコースアウトは偶然ではなく、スピード・コース形状・車体安定性の 3 要因が重なり臨界を超えた結果。本記事は Speed/Geometry/Stability の 3-Trigger 判定モデル、レース現場でのリスク計数法、よくあるコースアウトパターンと対応セッティングを解説します。",
                "keywords": "ミニ四駆 コースアウト 原因, セッティング, ジャパンカップ, ブレーキ調整, 重心, ギア比, 安定性, コーナー対策, 速度制御, トリガーモデル, ミニ四駆 改造",
                "breadcrumb": "コースアウト判定モデル",
                "h1_for_ld": "ミニ四駆がコースアウトする原因?Speed / Geometry / Stability 3-Trigger モデル",
            },
        },
    },
    # ---------- g12:先選別後磨合 —— 用電流讀出馬達體質(methodology hub)----------
    {
        "slug": "motor-selection-before-break-in",
        "key": "g12",
        "published": "2026-07-02",
        "updated": "2026-09-04",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "先選別,後磨合:用電流讀出馬達體質 | MotorLab",
                "description": "同一批、同型號的馬達,體質天生不同。磨合只能改善電刷與整流子的接觸面,鐵芯、磁路、動平衡的先天差異磨不掉。本文教你先量測、後磨合:用無載電流當損耗轉矩指標,先挑出體質好的個體,再把時間與碳刷壽命投資在值得的馬達上。",
                "keywords": "馬達選別, 選馬達, 磨馬達, 馬達磨合, 損耗轉矩, 無載電流, 馬達體質, 馬達挑選, Kt 轉矩常數, Km 馬達常數, Ke, MotorLab",
                "breadcrumb": "馬達選別",
                "h1_for_ld": "先選別,後磨合:用電流讀出馬達體質",
            },
            "en": {
                "title": "Select Motors Before Break-in: Grade by Current | MotorLab",
                "description": "Same batch, unequal motors. Measure before break-in: no-load current is a loss-torque index — grade motors first, invest break-in only in the good ones.",
                "keywords": "motor selection, motor grading, Mini 4WD motor, no-load current, loss torque, torque constant Kt, motor constant Km, Ke, measure before break-in, MotorLab",
                "breadcrumb": "Select Before Break-in",
                "h1_for_ld": "Select Motors Before Break-in: Read a Motor's Constitution by Current",
            },
            "ja": {
                "title": "選別してから慣らす:電流でモーターの素性を読む | MotorLab",
                "description": "同じロット・同じ型番でもモーターの素性は違う。慣らしで直るのはブラシと整流子の接触面だけで、鉄芯・磁路・バランスの先天差は消えない。先に測って後で慣らす:無負荷電流を損失トルク指標に素性の良い個体を選び、時間とブラシ寿命を価値ある個体に投資する方法。",
                "keywords": "モーター選別, モーター 選び方, モーター慣らし, 損失トルク, 無負荷電流, 素性, トルク定数 Kt, モーター定数 Km, Ke, MotorLab",
                "breadcrumb": "モーター選別",
                "h1_for_ld": "選別してから慣らす:電流でモーターの素性を読む",
            },
        },
    },
    # ---------- g13:磨馬達要磨多久 —— R 磨合曲線實測(methodology hub)----------
    {
        "slug": "motor-break-in-resistance-curve",
        "key": "g13",
        "published": "2026-07-07",
        "updated": "2026-09-04",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "磨馬達要磨多久?連續量測 560 次的磨合曲線 | MotorLab",
                "description": "磨馬達到底要磨多久?我們對同一顆 Mach-Dash PRO 連續量測 560 次,把內部電阻畫成一條磨合曲線:前 80 次爬升是接觸面成形、中段平穩是磨合完成、後段離散上升是衰退。看曲線何時轉平,就知道該不該繼續磨。",
                "keywords": "磨馬達, 磨馬達要磨多久, 馬達磨合, 磨合完成, 磨合曲線, 馬達壽命, 碳刷 接觸電阻, Mach-Dash PRO, 迷你四驅車 馬達實測, MotorLab",
                "breadcrumb": "磨合曲線實測",
                "h1_for_ld": "磨馬達到底要磨多久?一顆馬達連續量測 560 次給你答案",
            },
            "en": {
                "title": "How Long to Break In a Motor? 560 Runs, One Curve | MotorLab",
                "description": "How long to break in a motor? We ran one Mach-Dash PRO 560 times, plotting resistance: early rise, plateau, then rising scatter — read where it flattens.",
                "keywords": "motor break-in duration, how long to break in a motor, Mini 4WD motor break-in, break-in curve, motor life, brush contact resistance, Mach-Dash PRO, motor endurance test, MotorLab",
                "breadcrumb": "Break-in R Curve",
                "h1_for_ld": "How Long to Break In a Motor? 560 Runs on One Mach-Dash PRO, One Resistance Curve",
            },
            "ja": {
                "title": "モーター慣らしはどれくらい?連続 560 回計測の慣らし曲線 | MotorLab",
                "description": "モーター慣らしはどれくらい必要?同じ Mach-Dash PRO を連続 560 回計測し内部抵抗を 1 本の曲線に。最初の約 80 回の上昇は接触面形成、中盤の平坦は慣らし完了、後半のばらつき増大は劣化。曲線が平らになった点が慣らしをやめる目安。",
                "keywords": "モーター慣らし 時間, モーター慣らし どれくらい, ミニ四駆 モーター慣らし, 慣らし曲線, モーター 寿命, ブラシ 接触抵抗, マッハダッシュ PRO, モーター 耐久テスト, MotorLab",
                "breadcrumb": "慣らし曲線実測",
                "h1_for_ld": "モーター慣らしはどれくらい必要?同じモーターを連続 560 回計測した答え",
            },
        },
    },
    # ---------- g14:磨馬達控速 vs 控壓(methodology hub)----------
    {
        "slug": "motor-break-in-speed-vs-voltage",
        "key": "g14",
        "published": "2026-07-14",
        "updated": "2026-09-04",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "為什麼磨馬達要鎖轉速不鎖電壓?控速 vs 控壓 | MotorLab",
                "description": "幾乎所有人磨馬達都用「定電壓」,轉速只拿來量。但從物理看,決定磨合品質的是接觸面滑動速度(=轉速),不是電壓。本文從物理比較控電壓 vs 控轉速:為什麼定電壓下轉速會漂、跨馬達不一致,而閉環控速能鎖住條件、可重現。",
                "keywords": "磨馬達, 控速 控壓, 定電壓 磨合, 鎖轉速 磨合, 馬達磨合 電壓, 閉環控速, 磨合控制, 迷你四驅車 磨馬達, MotorLab",
                "breadcrumb": "控速 vs 控壓",
                "h1_for_ld": "為什麼磨馬達要鎖轉速,不鎖電壓?",
            },
            "en": {
                "title": "Why Break In a Motor at Fixed Speed, Not Fixed Voltage? | MotorLab",
                "description": "Everyone breaks in at fixed voltage — but break-in quality is set by RPM (the contact sliding speed), not voltage. Fixed-voltage vs fixed-speed, explained.",
                "keywords": "motor break-in control, fixed voltage vs fixed speed, closed-loop break-in, Mini 4WD motor break-in, break-in RPM, constant voltage break-in, brush seating, MotorLab",
                "breadcrumb": "Speed vs Voltage",
                "h1_for_ld": "Why Break In a Motor at Fixed Speed, Not Fixed Voltage",
            },
            "ja": {
                "title": "なぜモーター慣らしは電圧より回転数を固定すべき? | MotorLab",
                "description": "ほぼ全員が「定電圧」でモーター慣らしをし、回転数は測るだけ。だが物理的に慣らしの品質を決めるのは接触面の摺動速度(=回転数)で、電圧ではない。定電圧 vs 定回転数を物理から比較:なぜ定電圧では回転数がずれ再現できないのか。",
                "keywords": "モーター慣らし 制御, 定電圧 定回転数, 閉ループ 慣らし, ミニ四駆 モーター慣らし, 慣らし 回転数, 定電圧 慣らし, MotorLab",
                "breadcrumb": "定電圧 vs 定回転数",
                "h1_for_ld": "なぜモーター慣らしは電圧ではなく回転数を固定するのか?",
            },
        },
    },
    # ---------- g15:導電油磨馬達(methodology hub)----------
    {
        "slug": "conductive-oil-motor-break-in",
        "key": "g15",
        "published": "2026-07-17",
        "updated": "2026-07-17",
        "type": "guides",
        "i18n": {
            "zh": {
                "title": "導電油磨馬達真的有效嗎?轉速升高的真相 | MotorLab",
                "description": "導電油(導電性磨合油)磨馬達,加了轉速立刻上升、聲音變順,真的把馬達磨好了嗎?本文從物理拆解:轉速升高有一部分是碳粉暫時導電的假象,不等於接觸面磨好。持平分析導電油的優缺點、短期與長期差異,以及怎麼判斷馬達真實的磨合狀態。",
                "keywords": "導電油, 導電油 磨馬達, 導電性磨合油, 磨馬達 油, 馬達磨合油, 磨馬達, 馬達磨合, 迷你四驅車 馬達, 導電油 有效嗎, MotorLab",
                "breadcrumb": "導電油磨馬達",
                "h1_for_ld": "導電油磨馬達真的有效嗎?轉速升高背後的物理真相",
            },
            "en": {
                "title": "Does Conductive Oil Really Help Motor Break-In? | MotorLab",
                "description": "Conductive oil spikes RPM instantly \u2014 but part of that jump is carbon bridging contacts, not a better contact face. What's real and what's illusion, fairly.",
                "keywords": "conductive oil, conductive break-in oil, motor break-in oil, Mini 4WD motor oil, does conductive oil work, motor break-in, brush commutator, MotorLab",
                "breadcrumb": "Conductive Oil",
                "h1_for_ld": "Does Conductive Oil Really Break In a Motor? The Physics Behind the RPM Jump",
            },
            "ja": {
                "title": "導電オイルは慣らしに効く?回転数上昇の正体 | MotorLab",
                "description": "導電オイル(導電性慣らしオイル)でモーター慣らしをすると回転数が一気に上がり音も滑らかに。でも本当に慣らせている?物理で分解すると、その回転数上昇の一部はカーボン粉が接点を一時的に導通させる見かけで、接触面が良くなったわけではない。導電オイルの利点と欠点、短期と長期、そして本当の慣らし状態の見方を公平に解説。",
                "keywords": "導電オイル, モーター慣らしオイル, 慣らしオイル, ミニ四駆 モーター慣らし, 導電オイル 効果, モーター オイル, ブラシ コミュテーター, MotorLab",
                "breadcrumb": "導電オイル",
                "h1_for_ld": "導電オイルは本当にモーターを慣らせる?回転数上昇の物理的な正体",
            },
        },
    },
    {
        "slug": "motor-slow-causes-fixes",
        "key": "g16",
        "published": "2026-07-17",
        "updated": "2026-09-04",
        "type": "guides",
        "i18n": {
            "zh": {
            "title": "馬達變慢、沒力了?5 個原因與對策(先別急著換) | MotorLab",
            "description": "馬達突然變慢、沒力,不一定是壽命到了。本文把「馬達變慢」拆成 5 個常見原因 —— 電池、髒污、潤滑、退磁、電刷磨損,分清可逆與不可逆,教你用一套快速流程判斷該清、該養、還是該退役,別急著花錢換新。",
            "keywords": "馬達變慢, 馬達沒力, 馬達 轉速下降, 馬達 變慢 原因, 迷你四驅車 馬達 變慢, 馬達 退磁, 四驅車 馬達, MotorLab",
            "breadcrumb": "馬達變慢原因",
            "h1_for_ld": "馬達變慢、沒力了?5 個原因與對策",
            },
            "en": {
            "title": "Mini 4WD Motor Got Slow? 5 Causes and Fixes | MotorLab",
            "description": "A Mini 4WD motor that suddenly got slow is not always worn out. This breaks slow motor into 5 common causes — battery, dirt, lube, demagnetization, brush wear — reversible vs not, with a quick flow to decide: clean, maintain, or retire.",
            "keywords": "Mini 4WD motor slow, motor lost power, motor RPM drop, why motor got slow, motor demagnetization, Mini 4WD motor, MotorLab",
            "breadcrumb": "Motor Got Slow",
            "h1_for_ld": "Mini 4WD Motor Got Slow? 5 Causes and Fixes",
            },
            "ja": {
            "title": "ミニ四駆モーターが遅くなった?5 つの原因と対処 | MotorLab",
            "description": "モーターが急に遅く・パワーダウンしたのは寿命とは限りません。「遅くなった」を 5 つの原因 —— 電池・汚れ・潤滑・減磁・ブラシ摩耗 —— に分解し、可逆か不可逆かを見分けて、洗う・整備する・引退のどれかを素早く判断する流れを解説。すぐ買い替える前に。",
            "keywords": "ミニ四駆 モーター 遅い, モーター パワーダウン, モーター 回転数 低下, モーター 遅くなった 原因, モーター 減磁, ミニ四駆 モーター, MotorLab",
            "breadcrumb": "モーターが遅い",
            "h1_for_ld": "ミニ四駆モーターが遅くなった?5 つの原因と対処",
            },
        },
    },
    # ---------- g17:智慧磨合宣傳頁(磨合何時該停,12 小時過磨實驗)----------
    #             = 效能對比「15 款馬達同條件實測」系列起始章
    {
        "slug": "when-to-stop-motor-break-in",
        "key": "g17",
        "published": "2026-07-23",
        "updated": "2026-09-04",
        "type": "benchmarks",
        "i18n": {
            "zh": {
                "title": "馬達越磨越快,其實已磨壞?12 小時實測:磨合何時該停 | MotorLab",
                "description": "馬達磨合要磨多久?我們把一顆 Mach-Dash PRO 連續磨 12 小時、超過 550 萬轉:收益一小時就領完,繼續磨轉速反而越磨越快——那是磁力流失的假象,體質不可逆下滑。智慧磨合偵測穩態自動停,替你停在剛剛好。",
                "keywords": "馬達磨合 何時停, 磨合 磨多久, 過度磨合, 馬達 過磨, 智慧磨合, 田宮 15 款馬達 實測, 迷你四驅車 馬達磨合, MotorLab",
                "breadcrumb": "磨合何時該停",
                "h1_for_ld": "轉速越磨越快,其實已磨壞了?12 小時連續磨給你看",
            },
            "en": {
                "title": "Motor Faster the Longer You Run It? When to Stop Break-In: a 12-Hour Test | MotorLab",
                "description": "How long should motor break-in run? We ground one Mach-Dash PRO for 12 straight hours — over 5.5 million revolutions. The gains were banked within an hour; grinding on made RPM climb, an illusion of fading magnets while the motor irreversibly declined. Smart break-in detects steady state and stops at just right.",
                "keywords": "when to stop motor break-in, how long to break in mini 4wd motor, over break-in motor, motor break-in time, smart break-in, tamiya 15 motor test, MotorLab",
                "breadcrumb": "When to Stop Break-In",
                "h1_for_ld": "Faster the Longer You Run It — Or Already Damaged? A 12-Hour Nonstop Break-In",
            },
            "ja": {
                "title": "ミニ四駆 モーター慣らし 失敗の正体:寿命まで 12 時間回した実測 | MotorLab",
                "description": "モーター慣らしの失敗で最も多いのが「回しすぎ」。Mach-Dash PRO 1 個を寿命が尽きるまで連続 12 時間・550 万回転回した実測:利得は最初の 1 時間で出切り、その後は回転数だけが上がる——磁力低下の錯覚で、体質は不可逆に低下。スマート慣らしは定常状態を検出し、ちょうどいいところで自動停止します。",
                "keywords": "ミニ四駆 モーター慣らし 失敗, ミニ四駆 モーター 寿命, ミニ四駆 モーター 死亡, ミニ四駆 慣らし 時間, モーター 回しすぎ, スマート慣らし, タミヤ 15 機種 実測, MotorLab",
                "breadcrumb": "慣らしの止めどき",
                "h1_for_ld": "回すほど速くなるのは慣らし失敗のサイン?寿命まで 12 時間回してみた",
            },
        },
    },
    # ---------- g18:洗馬達 benchmark(衰退拆解 #02;接續 g17 的後續測試)----------
    {
        "slug": "does-washing-a-motor-work",
        "key": "g18",
        "published": "2026-07-24",
        "updated": "2026-09-04",
        "type": "benchmarks",
        "i18n": {
            "zh": {
                "title": "洗馬達有用嗎?洗後跑 11 小時實測給你看 | MotorLab",
                "description": "洗馬達真的有用嗎?我們把一顆衰退的 Mach-Dash PRO 洗淨後連續操 11 小時實測:髒污洗得掉、體質 +5.9 分而且留得住;但電刷與整流子的磨損洗不回,接觸穩定度卡在 44%(健康是 24~26%)。第一次用數據把「洗得回」與「洗不回」分清楚,附去漬油掏空軸承的翻車實錄。",
                "keywords": "洗馬達, 洗馬達有用嗎, 馬達清洗, 四驅車洗馬達, 去漬油 馬達, 馬達衰退, 迷你四驅車 馬達, MotorLab",
                "breadcrumb": "洗馬達有用嗎",
                "h1_for_ld": "洗馬達有用嗎?洗後跑 11 小時給你看",
            },
            "en": {
                "title": "Does Washing a Mini 4WD Motor Work? An 11-Hour Test | MotorLab",
                "description": "Does washing a motor actually work? We washed a decayed Mach-Dash PRO and ran it 11 hours straight. Dirt comes off (+5.9 constitution, and it stays); brush and commutator wear does not — contact stability stayed stuck at 44% versus 24-26% for a healthy unit. The first time recoverable vs unrecoverable decay was split cleanly by data, plus a bearing-seizure cautionary tale.",
                "keywords": "does washing a motor work, clean mini 4wd motor, motor wash, degreaser motor, motor decay, mini 4wd motor, MotorLab",
                "breadcrumb": "Does Washing Work",
                "h1_for_ld": "Does Washing a Motor Work? An 11-Hour Test",
            },
            "ja": {
                "title": "モーター洗浄は効果ある?洗浄後 11 時間の実測 | MotorLab",
                "description": "モーター洗浄は本当に効くのか?劣化した Mach-Dash PRO を洗浄後 11 時間連続運転で実測:汚れは落ちて体質 +5.9、しかも戻らない;だがブラシと整流子の摩耗は戻らず、接触安定度は 44% のまま(健康は 24~26%)。「戻る劣化」と「戻らない劣化」を初めてデータで分離、ベアリング油枯渇の失敗談も。",
                "keywords": "ミニ四駆 モーター 洗浄, モーター 掃除 効果, 洗浄 効く, パーツクリーナー モーター, モーター 劣化, ミニ四駆 モーター, MotorLab",
                "breadcrumb": "洗浄は効く?",
                "h1_for_ld": "モーター洗浄は効果ある?11 時間の実測",
            },
        },
    },
    # ---------- g19:電擊修復 benchmark(衰退拆解 #03;接續 g18 的後續測試)----------
    {
        "slug": "revive-dead-motor-electric-shock",
        "key": "g19",
        "published": "2026-07-27",
        "updated": "2026-09-04",
        "type": "benchmarks",
        "i18n": {
            "zh": {
                "title": "退役馬達還有救嗎?電擊修復實測:磁力充得回、磨損救不回 | MotorLab",
                "description": "退役死亡的馬達還有救嗎?我們對一顆退役 Mach-Dash PRO 做「電擊修復」實測:一次 9V 電擊把流失的磁力充回 +18%(可逆但暫時,運轉 6.7 小時後仍保留 63%);但碳刷、整流子的磨損,電擊、清洗都救不回。原理是工業界的變磁通記憶馬達 VFMM。",
                "keywords": "退役馬達 修復, 馬達電擊, 馬達充磁, 馬達磁力 恢復, VFMM, 迷你四驅車 馬達, 馬達磨損, MotorLab",
                "breadcrumb": "電擊修復",
                "h1_for_ld": "退役死亡的馬達還有救嗎?馬達電擊修復實驗給你看",
            },
            "en": {
                "title": "Can a Dead Motor Be Revived? An Electric-Shock Repair Test | MotorLab",
                "description": "Can a dead, retired motor be saved? We ran an electric-shock repair on a retired Mach-Dash PRO: one 9V shock recharged the lost magnetism +18% (reversible but temporary — 63% still kept after a 6.7-hour run). But brush and commutator wear can't be shocked or washed back. The principle: the industrial Variable Flux Memory Motor (VFMM).",
                "keywords": "revive dead motor, motor electric shock repair, re-magnetize motor, restore motor magnetism, VFMM, mini 4wd motor, motor wear, MotorLab",
                "breadcrumb": "Shock Repair",
                "h1_for_ld": "Can a Dead, Retired Motor Be Saved? An Electric-Shock Repair Experiment",
            },
            "ja": {
                "title": "死んだミニ四駆モーターは救える?電気ショック修復の実測 | MotorLab",
                "description": "引退して死んだモーターは救えるのか?引退した Mach-Dash PRO に電気ショック修復を実施:9V 一発で抜けた磁力を +18% 充て直せた(可逆だが一時的、6.7 時間運転後も 63% 保持)。だがブラシ・整流子の摩耗はショックも洗浄も戻せない。原理は産業用の可変磁束メモリーモーター VFMM。",
                "keywords": "ミニ四駆 モーター 死亡, ミニ四駆 モーター 寿命, モーター 復活, モーター 電気ショック, モーター 着磁, 磁力 回復, VFMM, MotorLab",
                "breadcrumb": "電気ショック修復",
                "h1_for_ld": "引退して死んだモーターは救える?電気ショック修復実験",
            },
        },
    },
    # ---------- g20:AI 智慧磨合前後實測(benchmarks hub)----------
    {
        "slug": "ai-smart-break-in-before-after",
        "key": "g20",
        "published": "2026-08-05",
        "updated": "2026-12-26",
        "type": "benchmarks",
        "i18n": {
            "zh": {
                "title": "AI 智慧磨合前後實測:轉速+2.7%、扭力持平不傷磁鐵 | MotorLab",
                "description": "AI 智慧磨合到底有沒有效?一顆全新 Mach-Dash PRO,磨前量一次 → AI 自動磨到停 → 降溫後再量一次。結果:同電壓轉速 +2.7%、帶動更省力、扭力持平(不傷磁鐵)。全新品內耗微升是正常,判讀看轉速上升。",
                "keywords": "AI 智慧磨合, 馬達磨合 前後, 磨合有效嗎, 磨合實測, 磨馬達 效果, Mach-Dash PRO, 迷你四驅車 馬達磨合, MotorLab",
                "breadcrumb": "AI 磨合前後實測",
                "h1_for_ld": "AI 智慧磨合前後,數據變了什麼?一顆全新馬達的前後對照實測",
            },
            "en": {
                "title": "AI Smart Break-in Before & After: +2.7% RPM, Torque Held | MotorLab",
                "description": "Does AI smart break-in work? A brand-new Mach-Dash PRO, measured before and after one automatic break-in run: +2.7% RPM, less drive voltage, torque held.",
                "keywords": "AI smart break-in, motor break-in before after, does break-in work, break-in test, Mini 4WD motor break-in, Mach-Dash PRO, MotorLab",
                "breadcrumb": "Break-in Before/After",
                "h1_for_ld": "AI Smart Break-in, Before & After: A Back-to-Back Test on One Brand-New Motor",
            },
            "ja": {
                "title": "AI スマート慣らし前後の実測:回転+2.7%、トルク維持で磁石無害 | MotorLab",
                "description": "AI スマート慣らしは本当に効くのか?新品 Mach-Dash PRO を慣らし前に測定 → 自動で慣らして停止 → 冷ましてから再測定。結果:同電圧で回転 +2.7%、駆動がより省力、トルク維持(磁石無害)。新品の内耗微増は正常で、判読は回転上昇を見る。",
                "keywords": "AI スマート慣らし, モーター慣らし 前後, 慣らし 効果, 慣らし 実測, ミニ四駆 モーター慣らし, マッハダッシュ PRO, MotorLab",
                "breadcrumb": "慣らし前後の実測",
                "h1_for_ld": "AI スマート慣らしの前後で何が変わった?新品モーター 1 個の前後比較実測",
            },
        },
    },
]

# UI 字串(教學頁面通用元件:nav / 麵包屑 / 分頁)
#   bc_section:依文章 type 的麵包屑中段標籤,對應 HANDOFF D23 五個分類資料夾
UI_STRINGS = {
    "zh": {
        "back_home": "← 回首頁",
        "bc_home": "首頁",
        "bc_guides": "教學",  # 舊鍵保留(向後相容,新文章用 bc_section)
        "prev": "← 上一篇",
        "next": "下一篇 →",
        "home_label": "回教學首頁",
        "read_more": "閱讀完整文章 →",
        "byline": "編輯者:MotorLab Team",
        "date_pub": "發表",
        "date_upd": "更新",
        "hub_count": "{n} 篇文章 →",
        "bc_section": {
            "guides": "教學",
            "benchmarks": "效能對比",
            "system": "系統",
            "docs": "文件",
            "knowledge_base": "知識庫",
            "methodology": "方法論",
        },
    },
    "en": {
        "back_home": "← Back to home",
        "bc_home": "Home",
        "bc_guides": "Guides",
        "prev": "← Previous",
        "next": "Next →",
        "home_label": "Back to guides",
        "read_more": "Read full article →",
        "byline": "Edited by MotorLab Team",
        "date_pub": "Published",
        "date_upd": "Updated",
        "hub_count": "{n} articles →",
        "bc_section": {
            "guides": "Guides",
            "benchmarks": "Benchmarks",
            "system": "System",
            "docs": "Docs",
            "knowledge_base": "Knowledge Base",
            "methodology": "Methodology",
        },
    },
    "ja": {
        "back_home": "← ホームへ戻る",
        "bc_home": "ホーム",
        "bc_guides": "ガイド",
        "prev": "← 前の記事",
        "next": "次の記事 →",
        "home_label": "ガイド一覧へ",
        "read_more": "全文を読む →",
        "byline": "編集者:MotorLab Team",
        "date_pub": "公開",
        "date_upd": "更新",
        "hub_count": "{n} 件の記事 →",
        "bc_section": {
            "guides": "ガイド",
            "benchmarks": "ベンチマーク",
            "system": "システム",
            "docs": "ドキュメント",
            "knowledge_base": "ナレッジベース",
            "methodology": "方法論",
        },
    },
}

# ---------- g21~:內文放在 articles_data.py 的文章(工單 #36 起)----------
#   這類文章的稿件由韌體側提供(Markdown),用 _articles_md2data.py 轉成 articles_data.py。
#   內文不放進母版的 i18n(避免首頁變肥);母版裡沒有它們的 <article>,建置時由
#   inject_data_articles() 把殼(tag / 標題 / lead / 空的內文容器)補進 guides-grid,
#   build_guide_page() 再把該語言的內文填進容器。
from articles_data import ARTICLE_GUIDES, ARTICLE_SHELL, ARTICLE_BODIES, ABOUT
GUIDES += ARTICLE_GUIDES


def inject_data_articles(src_html, i18n):
    """把 articles_data 的文章殼插進母版字串,並把 tag/title/lead 併入 i18n。"""
    shells = []
    for key, by_lang in ARTICLE_SHELL.items():
        zh = by_lang["zh"]
        shells.append(
            f'      <article class="guide-article">\n'
            f'        <span class="guide-tag" data-i18n="{key}.tag">{zh["tag"]}</span>\n'
            f'        <h3 data-i18n="{key}.title">{zh["title"]}</h3>\n'
            f'        <p class="guide-lead" data-i18n="{key}.lead">{zh["lead"]}</p>\n'
            f'        <div class="guide-body" data-article-body="{key}"></div>\n'
            f'      </article>\n'
        )
        for lang, v in by_lang.items():
            for f in ("tag", "title", "lead"):
                i18n.setdefault(lang, {})[f"{key}.{f}"] = v[f]
    end = src_html.index("<!-- Changelog -->")
    pos = src_html.rindex("</article>", 0, end) + len("</article>")
    return src_html[:pos] + "\n" + "".join(shells) + src_html[pos:]


# slug 與 g{n} 的快速反查
SLUG_BY_GKEY = {g["key"]: g["slug"] for g in GUIDES}
# 文章 type 的快速反查(D23 分類,default 為 guides 維持向後相容)
TYPE_BY_GKEY = {g["key"]: g.get("type", "guides") for g in GUIDES}

# ============================================================
# HUBS:首頁知識庫的 3 個入口分類 + 對應的獨立 hub 頁面
#   URL:    /{lang_prefix}/{slug}/index.html
#   include:該 hub 收錄的 article g-key 列表(虛擬 curation,不動原文章 URL)
# 注意:guides / benchmarks hub 的 slug 與 D23 type 同名 — hub 頁正好放在
#       type 資料夾根目錄(/guides/index.html 同時是 hub 與 type 列表)。
#       methodology 是純 curation hub,實體文章仍住原本的 /guides/ 下。
# ============================================================
HUBS = [
    {
        "slug": "guides",
        "include": ["g1", "g2", "g4", "g16", "g23"],
        "i18n": {
            "zh": {
                "title": "教學 — Mini 4WD® 馬達磨合與調校教學系列 | MotorLab",
                "description": "Mini 4WD® 馬達磨合的系統化教學系列 — 從新馬達為何要磨合的物理原理、4 個關鍵變數、10 階段標準流程、5 個常見錯誤,到「洗馬達 vs 磨合」的觀念釐清。",
                "h1": "教學",
                "lead": "從馬達磨合的科學原理、實作步驟、常見錯誤,到保養觀念。為新手與回鍋玩家準備的系統化教學系列。",
                "keywords": "馬達磨合教學, 馬達磨合教程, 四驅車馬達教學, 馬達磨合 how-to, Mini 4WD 教學",
            },
            "en": {
                "title": "Mini 4WD® Motor Tuning Guides | MotorLab",
                "description": "Systematic Mini 4WD motor break-in guides: the physics, the 10-stage procedure, common mistakes and wash-vs-break-in. For new and returning racers.",
                "h1": "Guides",
                "lead": "How-to articles covering the physics, practical steps, common mistakes, and maintenance concepts behind Mini 4WD motor tuning. For new and returning racers.",
                "keywords": "Mini 4WD motor tuning guides, motor break-in tutorial, how to break in Mini 4WD motors, Tamiya motor guides",
            },
            "ja": {
                "title": "Mini 4WD® モーター調整ガイド集 | MotorLab",
                "description": "Mini 4WD® モーター慣らしの体系的ガイド集 — 新品モーターに慣らしが必要な物理原理、4 つの重要制御変数、10 段階標準フロー、よくある間違い、洗浄 vs 慣らしの概念整理。",
                "h1": "ガイド",
                "lead": "モーター慣らしの科学的原理、実践手順、よくある間違い、メンテナンス概念を網羅。初心者から復帰勢まで向けの体系的ガイド集。",
                "keywords": "ミニ四駆 モーター 慣らし ガイド, モーター 調整 how-to, タミヤ モーター ガイド, ブレークイン 手順",
            },
        },
    },
    {
        "slug": "benchmarks",
        "include": ["g3", "g9", "g21", "g22", "g17", "g18", "g19", "g20"],
        "i18n": {
            "zh": {
                "title": "效能對比 — 田宮 Mini 4WD® 馬達規格速查 | MotorLab",
                "description": "田宮 Mini 4WD® 馬達官方規格速查與磨合策略對照 — 涵蓋 8 款主流入門/進階馬達,以及全 15 款 PRO + 標準系列完整對照(RPM、扭力、電流、比賽合規)。",
                "h1": "效能對比",
                "lead": "Mini 4WD 各款馬達的官方規格速查與性能對照,協助你依車架類型與賽道特性挑選最佳搭配。",
                "keywords": "田宮馬達規格對照, Mini 4WD 馬達速查, Tamiya motor specs, Mini 4WD PRO 馬達, 紅二, 黑金剛, Hyper Dash, Plasma Dash",
            },
            "en": {
                "title": "Tamiya Mini 4WD® Motor Specs & Benchmarks | MotorLab",
                "description": "Quick-reference specs and benchmarks for Tamiya Mini 4WD motors: 8 mainstream models plus the full 15-motor PRO + standard lineup with RPM, torque and current.",
                "h1": "Benchmarks",
                "lead": "Official specs and benchmarks for Mini 4WD motors. Pick the right motor for your chassis and course profile.",
                "keywords": "Tamiya Mini 4WD motor specs, Mini 4WD PRO motors, motor benchmarks, Hyper-Dash PRO, Plasma-Dash, Sprint-Dash, Tamiya motor comparison",
            },
            "ja": {
                "title": "タミヤ Mini 4WD® モーター規格対照 | MotorLab",
                "description": "タミヤ Mini 4WD® モーターの公式スペック速査と慣らし戦略対照表 — 主要 8 種モーター + 全 15 種 PRO・標準シリーズの RPM、トルク、電流、公式競技ルールを網羅。",
                "h1": "ベンチマーク",
                "lead": "タミヤ Mini 4WD モーターの公式仕様とベンチマーク対照。シャーシタイプとコース特性に応じたモーター選びに。",
                "keywords": "タミヤ ミニ四駆 モーター 規格, Mini 4WD PRO モーター, モーター ベンチマーク, ハイパーダッシュ PRO, プラズマダッシュ, スプリントダッシュ",
            },
        },
    },
    {
        "slug": "methodology",
        "include": ["g5", "g6", "g7", "g8", "g10", "g11", "g12", "g13", "g14", "g15"],
        "i18n": {
            "zh": {
                "title": "方法論 — Mini 4WD® 馬達分析與比賽策略 | MotorLab",
                "description": "從感覺到數據的進階方法論 — 為什麼磨合決定比賽勝負、5 個進階準備技巧、馬達分析三支柱、衰退徵兆與退役判定。職業車手的系統化思維。",
                "h1": "方法論",
                "lead": "進階分析方法與比賽策略系列 — 把馬達調校從「感覺」推進到「數據」,從個別技巧推進到系統化方法論。",
                "keywords": "馬達分析方法論, 馬達調校方法論, Mini 4WD 比賽策略, 馬達健康指紋, RPM 分析, 進階馬達準備",
            },
            "en": {
                "title": "Mini 4WD® Motor Analysis Methodology | MotorLab",
                "description": "Advanced Mini 4WD analysis methodology and race strategy: prep techniques, a three-pillar framework, degradation signs and crash prevention.",
                "h1": "Methodology",
                "lead": "Advanced analysis methodology and competitive strategy — moving motor tuning from feel-based to data-driven, from individual tips to systematic frameworks.",
                "keywords": "Mini 4WD motor analysis methodology, motor tuning methodology, racing strategy, motor health fingerprint, RPM analysis",
            },
            "ja": {
                "title": "Mini 4WD® モーター分析方法論 | MotorLab",
                "description": "感覚からデータへ — 上級者向け方法論:なぜ慣らしがレース結果を決めるか、勝者がやる 5 つの準備技、3 支柱分析フレームワーク、衰退診断。",
                "h1": "方法論",
                "lead": "上級分析方法論と競技戦略 — モーター調整を「感覚」から「データ」へ、個別テクニックから体系的フレームワークへ。",
                "keywords": "ミニ四駆 モーター 分析 方法論, モーター 調整 方法論, レース 戦略, モーター 健康指紋, RPM 分析",
            },
        },
    },
]

# guide key → hub slug 反查(讓首頁卡片轉換知道每張卡屬於哪個 hub)
HUB_BY_GKEY = {g_key: h["slug"] for h in HUBS for g_key in h["include"]}


# ============================================================
# SYSTEM:商品外觀/系統介紹頁(/system/<slug>/,D23 system 分類)
#   build_system_page() 產生圖文展示頁,內容皆在此 config(不在母版),
#   CSS 用母版 <style> 的 .sys-* 類別,沿用 .guide-page 的 nav/breadcrumb/footer。
#   images 為三語共用;features / gallery / dim_rows 為各語言 list。
#   dot:特色卡標題前的小圓點(對應實機可見元件顏色)— "" 表無圓點。
# ============================================================
SYSTEM = {
    "slug": "product-design",
    "type": "system",
    "images": {
        "hero": "/images/og/MotorLab_V1-1.png",
        "gallery": [
            "/images/og/MotorLab_V1-2.png",
            "/images/og/MotorLab_V1-5.png",
            "/images/og/MotorLab_V1-3.png",
            "/images/og/MotorLab_V1-4.png",
            "/images/og/MotorLab_V1-6.png",
        ],
        "dimensions": "/images/og/MotorLab_dimensions.png",
    },
    "i18n": {
        "zh": {
            "title": "馬達磨合機外觀設計:Mini 4WD® 精密測試機 | MotorLab",
            "description": "MotorLab 馬達磨合機的外觀設計介紹 — 低調黑一體機身、對稱雙側護柱、嵌入式字標、前置馬達夾持模組與側向主動散熱。160 × 81 × 90 mm 桌面尺寸,延續實機 Web UI 的工程儀器設計語言。",
            "keywords": "MotorLab 外觀, 馬達磨合機 外觀, 馬達磨合機 設計, 桌上馬達測試機, Mini 4WD 馬達磨合機",
            "breadcrumb": "商品外觀",
            "h1_for_ld": "MotorLab 馬達磨合機外觀設計",
            "eyebrow": "Product Design · 商品外觀",
            "hero_title": "為每一顆<br><span class='sys-accent'>Mini 4WD<span class='sys-reg'>®</span> 馬達</span><br>而生的精密測試機",
            "hero_p": "低調黑機身、對稱護柱、嵌入式字標 —— MotorLab 的外觀延續 Web UI 的工程儀器語言,把「桌上實驗室」的精密感做進每一道折線。",
            "chips": ["尺寸 <b>160 × 81 × 90 mm</b>", "機身 <b>低調黑</b>"],
            "dl_eyebrow": "Design Language · 設計語言",
            "dl_h2": "不是電器,是一台桌上實驗儀器",
            "dl_p": "機身採用低反光的低調黑塊體。形體上以對稱、厚實的雙側護柱包覆核心模組,既是搬運時的提把,也是運轉時的結構保護;所有外露元件(夾具、感測座、散熱口、狀態燈)都被收進俐落的折線之中,沒有多餘裝飾,只留下工程感。",
            "feat_eyebrow": "Exterior Highlights · 外觀特色",
            "feat_h2": "每一個細節都有功能",
            "feat_lead": "外觀上看得到的每一處設計,都對應一個實際用途 —— 從夾持、散熱到狀態提示。",
            "features": [
                {"dot": "", "t": "低調黑機身", "d": "厚實塊體搭配導角折線,低反光表面減少桌面雜光干擾;正面嵌入式「MotorLab」字標,品牌識別一體成形。"},
                {"dot": "", "t": "對稱雙側護柱", "d": "兩側立柱兼具提把與防護機能,搬運時好握、運轉時保護核心模組,也讓整體視覺維持力學上的對稱平衡。"},
                {"dot": "sys-dot-red", "t": "前置馬達夾持模組", "d": "正面陽極夾具搭配感測座,馬達一放即定位,是整台機器的視覺焦點,也是量測精度的起點。"},
                {"dot": "sys-dot-cyan", "t": "側向主動散熱", "d": "側面內嵌散熱風扇與導風開口,長時間磨合也能維持穩定工作溫度,風道收在機身輪廓之內不破壞造型。"},
                {"dot": "sys-dot-blue", "t": "自訂多彩指示燈", "d": "一眼辨識電源與運轉狀態;極簡的單點光源,呼應儀器級的克制美學。"},
                {"dot": "", "t": "精巧桌面尺寸", "d": "160 × 81 × 90 mm 的緊湊體積,單手可移動,輕鬆融入任何工作桌或維修檯,不佔空間。"},
            ],
            "gal_eyebrow": "Gallery · 多角度檢視",
            "gal_h2": "360° 看清每一面",
            "gallery_caps": [
                {"b": "正視", "tag": "FRONT", "d": "對稱護柱包覆中央夾持模組,字標與狀態燈一字排開。"},
                {"b": "裝載", "tag": "MOUNTED", "d": "馬達置入夾具、鎖上感測座的實際使用狀態。"},
                {"b": "散熱面", "tag": "SIDE", "d": "側向散熱風扇與沉孔鎖點,工程結構一覽無遺。"},
                {"b": "俯視", "tag": "TOP", "d": "感測座與夾持軸線由上而下對齊,佈局工整。"},
                {"b": "透視圖", "tag": "X-RAY", "d": "半透視視角下的內部佈局。"},
            ],
            "dim_eyebrow": "Dimensions · 尺寸與結構",
            "dim_h2": "三視圖與尺寸",
            "dim_lead": "完整三視圖 + 立體圖,所有尺寸以毫米(mm)標示。",
            "dim_rows": [
                {"k": "長度 Length", "v": "160", "u": "mm"},
                {"k": "寬度 Width", "v": "81", "u": "mm"},
                {"k": "高度 Height", "v": "90", "u": "mm"},
                {"k": "機身配色 Finish", "v": "低調黑", "u": ""},
            ],
        },
        "en": {
            "title": "Mini 4WD Motor Break-in Machine: Hardware Design | MotorLab",
            "description": "The exterior design of the MotorLab Mini 4WD® break-in machine: a low-key matte-black unibody with front clamp module and active cooling, 160x81x90 mm.",
            "keywords": "MotorLab product design, motor break-in machine design, Mini 4WD motor tester, desktop motor test rig, matte black enclosure",
            "breadcrumb": "Product Design",
            "h1_for_ld": "MotorLab Motor Break-in Machine — Exterior Design",
            "eyebrow": "Product Design",
            "hero_title": "A precision rig built<br>for every <span class='sys-accent'>Mini 4WD<span class='sys-reg'>®</span> motor</span>",
            "hero_p": "Low-key matte black body, symmetric guard pillars, an embedded wordmark — MotorLab's exterior carries the engineering-instrument language of its Web UI, folding desktop-lab precision into every chamfered edge.",
            "chips": ["Size <b>160 × 81 × 90 mm</b>", "Finish <b>Matte black</b>"],
            "dl_eyebrow": "Design Language",
            "dl_h2": "Not an appliance — a desktop lab instrument",
            "dl_p": "The body is a low-reflection matte-black block. Symmetric, substantial guard pillars wrap the core module — a carry handle when moving it, structural protection while running. Every exposed element (clamp, sensor seat, cooling vent, status light) is tucked into clean folds: no decoration, only engineering.",
            "feat_eyebrow": "Exterior Highlights",
            "feat_h2": "Every detail has a function",
            "feat_lead": "Every visible design choice on the exterior maps to a real purpose — from clamping and cooling to status indication.",
            "features": [
                {"dot": "", "t": "Matte black unibody", "d": "A solid block with chamfered folds; the low-reflection surface cuts desktop glare, and the front-embedded “MotorLab” wordmark makes branding part of the form."},
                {"dot": "", "t": "Symmetric guard pillars", "d": "The two pillars double as a carry handle and protection — easy to grip when moving, shielding the core module while running, and keeping the whole form mechanically balanced."},
                {"dot": "sys-dot-red", "t": "Front motor-clamp module", "d": "An anodized clamp plus sensor seat on the front: drop a motor in and it locates instantly — the visual focal point, and the starting point of measurement accuracy."},
                {"dot": "sys-dot-cyan", "t": "Side active cooling", "d": "A built-in fan and air channel on the side hold a stable working temperature through long break-in runs, with the airflow path tucked inside the silhouette."},
                {"dot": "sys-dot-blue", "t": "Custom multi-color indicator", "d": "Read power and run state at a glance; a minimal single point of light, echoing the instrument-grade restraint."},
                {"dot": "", "t": "Compact desktop size", "d": "At 160 × 81 × 90 mm it moves with one hand and slips onto any workbench or repair desk without taking over the space."},
            ],
            "gal_eyebrow": "Gallery",
            "gal_h2": "See every face, 360°",
            "gallery_caps": [
                {"b": "Front", "tag": "FRONT", "d": "Symmetric pillars wrap the central clamp module; wordmark and status light line up across the face."},
                {"b": "Mounted", "tag": "MOUNTED", "d": "A motor seated in the clamp with the sensor seat locked down — the actual in-use state."},
                {"b": "Cooling side", "tag": "SIDE", "d": "Side cooling fan and counterbored mounting points — the engineering structure laid bare."},
                {"b": "Top", "tag": "TOP", "d": "Sensor seat and clamp axis align top-to-bottom; a tidy layout."},
                {"b": "See-through", "tag": "X-RAY", "d": "The internal layout under a semi-transparent view."},
            ],
            "dim_eyebrow": "Dimensions",
            "dim_h2": "Three views & dimensions",
            "dim_lead": "Full three-view drawing plus an isometric view, all dimensions in millimetres (mm).",
            "dim_rows": [
                {"k": "Length", "v": "160", "u": "mm"},
                {"k": "Width", "v": "81", "u": "mm"},
                {"k": "Height", "v": "90", "u": "mm"},
                {"k": "Finish", "v": "Matte black", "u": ""},
            ],
        },
        "ja": {
            "title": "モーター慣らし機の外観デザイン:Mini 4WD® 精密テスト機 | MotorLab",
            "description": "MotorLab モーター慣らし機の外観デザイン紹介 — 低反射のマットブラック一体ボディ、左右対称のガードピラー、埋め込みワードマーク、前面クランプ、側面アクティブ冷却。160 × 81 × 90 mm のデスクトップサイズ、実機 Web UI と同じ工学計器のデザイン言語。",
            "keywords": "MotorLab 外観, モーター慣らし機 デザイン, ミニ四駆 モーター テスト機, デスクトップ モーター測定機",
            "breadcrumb": "外観デザイン",
            "h1_for_ld": "MotorLab モーター慣らし機の外観デザイン",
            "eyebrow": "Product Design",
            "hero_title": "すべての<br><span class='sys-accent'>Mini 4WD<span class='sys-reg'>®</span> モーター</span>のために<br>生まれた精密テスト機",
            "hero_p": "低反射のマットブラックボディ、左右対称のガードピラー、埋め込みワードマーク —— MotorLab の外観は Web UI の工学計器の言語を受け継ぎ、「卓上ラボ」の精密さを一つひとつの折り線に込めています。",
            "chips": ["サイズ <b>160 × 81 × 90 mm</b>", "仕上げ <b>マットブラック</b>"],
            "dl_eyebrow": "Design Language",
            "dl_h2": "家電ではなく、卓上の計測器",
            "dl_p": "ボディは低反射のマットブラックの塊。左右対称で厚みのあるガードピラーがコアモジュールを包み、運搬時は取っ手に、稼働時は構造保護になります。露出する要素(クランプ、センサー座、冷却口、ステータスランプ)はすべて端正な折り線の中に収められ、装飾を排して工学的な質感だけを残しました。",
            "feat_eyebrow": "Exterior Highlights",
            "feat_h2": "すべてのディテールに機能がある",
            "feat_lead": "外観で見えるすべてのデザインが、実際の用途に対応しています —— クランプ、冷却からステータス表示まで。",
            "features": [
                {"dot": "", "t": "マットブラック一体ボディ", "d": "面取りされた折り線を備えた厚みのある塊。低反射の表面が卓上の雑光を抑え、前面に埋め込まれた「MotorLab」ワードマークがブランドを造形と一体化させます。"},
                {"dot": "", "t": "左右対称のガードピラー", "d": "2 本のピラーは取っ手と保護を兼ね、運搬時は握りやすく、稼働時はコアモジュールを守り、全体を力学的にバランスさせます。"},
                {"dot": "sys-dot-red", "t": "前面モータークランプ", "d": "前面のアノダイズドクランプとセンサー座。モーターを置くだけで即座に位置決めされ、視覚的な焦点であり、測定精度の起点でもあります。"},
                {"dot": "sys-dot-cyan", "t": "側面アクティブ冷却", "d": "側面に内蔵された冷却ファンと導風口が、長時間の慣らしでも安定した動作温度を保ちます。風路はシルエットの内側に収められています。"},
                {"dot": "sys-dot-blue", "t": "カスタム多色インジケーター", "d": "電源と稼働状態を一目で識別。ミニマルな単一光源が、計器グレードの抑制を表現します。"},
                {"dot": "", "t": "コンパクトな卓上サイズ", "d": "160 × 81 × 90 mm のコンパクトな体積で片手で移動でき、どんな作業机や整備台にも収まります。"},
            ],
            "gal_eyebrow": "Gallery",
            "gal_h2": "360°、すべての面を見る",
            "gallery_caps": [
                {"b": "正面", "tag": "FRONT", "d": "対称のピラーが中央のクランプモジュールを包み、ワードマークとステータスランプが一列に並びます。"},
                {"b": "装着", "tag": "MOUNTED", "d": "クランプにモーターを置き、センサー座を固定した実使用状態。"},
                {"b": "冷却面", "tag": "SIDE", "d": "側面の冷却ファンとざぐり穴の固定点 — 工学構造が一目で分かります。"},
                {"b": "上面", "tag": "TOP", "d": "センサー座とクランプ軸が上下で揃った、整然としたレイアウト。"},
                {"b": "透視", "tag": "X-RAY", "d": "半透視で見た内部レイアウト。"},
            ],
            "dim_eyebrow": "Dimensions",
            "dim_h2": "三面図と寸法",
            "dim_lead": "完全な三面図と立体図、寸法はすべてミリメートル(mm)表記。",
            "dim_rows": [
                {"k": "長さ Length", "v": "160", "u": "mm"},
                {"k": "幅 Width", "v": "81", "u": "mm"},
                {"k": "高さ Height", "v": "90", "u": "mm"},
                {"k": "仕上げ Finish", "v": "マットブラック", "u": ""},
            ],
        },
    },
}


# /lab/ 馬達型號篩選下拉清單(對齊磨合機韌體預設型號;"Other" 收尾)
# 三語共用(型號為英文專名,不在地化)。新增韌體型號時同步更新此處。
LAB_MOTOR_MODELS = [
    "Torque-Tuned 2 PRO", "Light-Dash PRO", "Atomic-Tuned 2 PRO", "Hyper-Dash PRO",
    "Rev-Tuned 2 PRO", "Mach-Dash PRO",
    "Torque-Tuned 2", "Light-Dash", "Sprint-Dash", "Atomic-Tuned 2", "Hyper-Dash 3",
    "Ultra-Dash", "Rev-Tuned 2", "Power-Dash", "Plasma-Dash", "Other",
]

# ============================================================
# LAB:全球磨合資料上傳/下載平台(/lab/,互動式 app 頁)
#   build_lab_page() 產生靜態殼 + 內嵌 app JS;後端是 Google Apps Script
#   (見 docs repo 的 LAB_UPLOAD_PLAN.md / gas/Code.gs)。
#   內容皆在此 config(不在母版),CSS 用母版 <style> 的 .lab-* 類別,
#   沿用 .guide-page 的 guide-nav / breadcrumb / footer(含 D10 商標聲明)。
#   "api_url":部署 GAS Web App 後把 /exec URL 填進來,再跑 build.py。
#   守 D6(不洩漏硬體型號)、D10(Mini 4WD®)、D13(不強調地域)。
# ============================================================
LAB = {
    "api_url": "https://script.google.com/macros/s/AKfycbwhKscBnh5EdzIjQP90wwWbm-AqWyeWm9pTE071mHpxHLOCEyoCOMudW89p3WTax-qi/exec",
    "i18n": {
        "zh": {
            "title": "全球馬達磨合資料庫:上傳/下載紀錄 | MotorLab",
            "description": "上傳你的 Mini 4WD® 馬達磨合機實測紀錄或下載全球玩家分享、經簽章驗證的磨合資料。下載原檔可直接匯入馬達磨合機重現。",
            "keywords": "馬達磨合資料, 馬達磨合紀錄分享, Mini 4WD 磨合數據, 馬達磨合設定下載, 磨合配方分享",
            "breadcrumb": "資料庫",
            "h1_for_ld": "全球馬達磨合資料庫",
            "eyebrow": "Data Lab · 全球馬達磨合資料庫",
            "hero_title": "上傳・下載<br><span class='lab-accent'>全球 Mini 4WD<span class='lab-reg'>®</span> 馬達磨合資料</span>",
            "hero_p": "把馬達磨合機產出的磨合配方紀錄分享給全世界或下載別人的配方,下載原檔可直接匯入你的馬達磨合機重現。",
            "up_eyebrow": "App · 上傳・下載",
            "up_h2": "分享與套用磨合配方",
            "app_cta": "請由 MotorLab Web UI 內進行上傳分享與下載套用。本頁僅供瀏覽全球玩家公開分享的磨合配方。",
            "tos": "公開分享的紀錄中,署名/國家欄位在你的馬達磨合機系統設定中設置,系統預設為匿名。如需移除已上傳的紀錄,請來信 motorlab.tw@gmail.com。",
            "ls_eyebrow": "Browse · 瀏覽",
            "ls_h2": "全球玩家的磨合紀錄",
            "ls_note": "馬達磨合資料庫中所有的配方檔由全球 MotorLab 使用者提供,使用者自行評估下載使用。",
            "f_motor": "馬達型號篩選",
            "f_country": "國家篩選",
            "f_comp_all": "全部",
            "f_comp_yes": "僅完整磨合",
            "f_comp_no": "僅中斷紀錄",
            "f_mode_all": "全部模式",
            "f_mode_v": "電壓模式",
            "f_mode_s": "轉速模式",
            "f_sort": "排序",
            "f_show": "顯示",
            "c_rpm": "最高轉速 R.P.M",
            "c_rpm_avg": "平均轉速 R.P.M",
            "c_current": "穩定值",
            "f_refresh": "重新整理",
            "ls_loading": "載入中…",
            "js": {
                "no_api": "資料服務尚未設定(管理員請填入 GAS 網址)。",
                "uploading": "上傳並驗證中…",
                "up_ok": "上傳成功,已收錄!",
                "up_dup": "這筆紀錄已經在資料庫裡了。",
                "up_err": "上傳失敗",
                "err_network": "網路錯誤,請稍後再試。",
                "empty": "目前沒有符合條件的紀錄。",
                "loading": "載入中…",
                "preparing": "準備下載原檔…",
                "c_motor": "馬達型號",
                "c_owner": "分享者",
                "c_country": "國家",
                "c_rpm": "最高轉速 R.P.M",
                "c_rpm_avg": "平均轉速 R.P.M",
                "c_current": "穩定值",
                "c_date": "磨合日期",
                "anon": "匿名",
                "incomplete": "中斷",
                "download": "下載原檔",
                "count": "共 {shown} / {total} 筆",
                "prev": "上一頁",
                "next": "下一頁"
            }
        },
        "en": {
            "title": "Global Motor Break-in Data Library | MotorLab",
            "description": "Upload your Mini 4WD® motor break-in records or download signature-verified data shared by racers worldwide — re-import the original file into your machine.",
            "keywords": "motor break-in data, Mini 4WD break-in records, motor tuning data sharing, break-in profile download, Mini 4WD telemetry",
            "breadcrumb": "Data Library",
            "h1_for_ld": "Global Motor Break-in Data Library",
            "eyebrow": "Data Lab",
            "hero_title": "Upload &amp; download<br><span class='lab-accent'>Mini 4WD<span class='lab-reg'>®</span> break-in data, worldwide</span>",
            "hero_p": "Share the break-in profiles your motor break-in machine produces with the world, or download someone else's profile — the original file re-imports straight into your machine.",
            "up_eyebrow": "App · Upload &amp; Download",
            "up_h2": "Share &amp; apply break-in profiles",
            "app_cta": "Upload, share, download and apply profiles from within the MotorLab Web UI. This page is for browsing the break-in profiles players share worldwide.",
            "tos": "For publicly shared records, the name/country fields are set in your motor break-in machine's system settings and default to anonymous. To remove an uploaded record, email motorlab.tw@gmail.com.",
            "ls_eyebrow": "Browse",
            "ls_h2": "Break-in records from racers worldwide",
            "ls_note": "All profiles in this library are submitted by MotorLab users worldwide. Download and use them at your own discretion.",
            "f_motor": "Filter by motor",
            "f_country": "Filter by country",
            "f_comp_all": "All",
            "f_comp_yes": "Completed only",
            "f_comp_no": "Interrupted only",
            "f_mode_all": "All modes",
            "f_mode_v": "Voltage",
            "f_mode_s": "Speed",
            "f_sort": "Sort",
            "f_show": "Show",
            "c_rpm": "Max R.P.M",
            "c_rpm_avg": "Avg R.P.M",
            "c_current": "Stable value",
            "f_refresh": "Refresh",
            "ls_loading": "Loading…",
            "js": {
                "no_api": "Data service not configured yet (admin: set the GAS URL).",
                "uploading": "Uploading and verifying…",
                "up_ok": "Uploaded and added!",
                "up_dup": "This record is already in the library.",
                "up_err": "Upload failed",
                "err_network": "Network error, please try again.",
                "empty": "No records match your filters.",
                "loading": "Loading…",
                "preparing": "Preparing the original file…",
                "c_motor": "Motor",
                "c_owner": "Shared by",
                "c_country": "Country",
                "c_rpm": "Max R.P.M",
                "c_rpm_avg": "Avg R.P.M",
                "c_current": "Stable value",
                "c_date": "Break-in date",
                "anon": "Anonymous",
                "incomplete": "Interrupted",
                "download": "Download",
                "count": "{shown} / {total} records",
                "prev": "Prev",
                "next": "Next"
            }
        },
        "ja": {
            "title": "グローバル モーター慣らしデータ庫 | MotorLab",
            "description": "Mini 4WD® モーター慣らし機の実測記録をアップロード、または世界中のレーサーが共有した署名検証済みデータをダウンロード。元ファイルをマシンに再インポートできます。",
            "keywords": "モーター慣らし データ, ミニ四駆 慣らし 記録 共有, モーター 調整 データ, 慣らし 設定 ダウンロード, ミニ四駆 テレメトリ",
            "breadcrumb": "データ庫",
            "h1_for_ld": "グローバル モーター慣らしデータ庫",
            "eyebrow": "Data Lab · データ庫",
            "hero_title": "アップロード・ダウンロード<br><span class='lab-accent'>世界の Mini 4WD<span class='lab-reg'>®</span> 慣らしデータ</span>",
            "hero_p": "モーター慣らし機が生成した慣らしレシピ記録を世界に共有、あるいは誰かのレシピをダウンロード —— 元ファイルはそのままモーター慣らし機に再インポートできます。",
            "up_eyebrow": "App · アップロード・ダウンロード",
            "up_h2": "慣らしレシピの共有と適用",
            "app_cta": "アップロード・共有・ダウンロード・適用は MotorLab Web UI 内で行ってください。本ページは世界中のプレイヤーが公開した慣らしレシピの閲覧専用です。",
            "tos": "公開共有される記録の名前/国の欄はモーター慣らし機のシステム設定で設定され、初期値は匿名です。記録の削除は motorlab.tw@gmail.com までご連絡ください。",
            "ls_eyebrow": "Browse · 一覧",
            "ls_h2": "世界のレーサーの慣らし記録",
            "ls_note": "このデータ庫のすべてのレシピは世界中の MotorLab ユーザーから提供されています。ダウンロード・利用は各自の判断でお願いします。",
            "f_motor": "モーターで絞り込み",
            "f_country": "国で絞り込み",
            "f_comp_all": "すべて",
            "f_comp_yes": "完走のみ",
            "f_comp_no": "中断のみ",
            "f_mode_all": "全モード",
            "f_mode_v": "電圧",
            "f_mode_s": "回転数",
            "f_sort": "並べ替え",
            "f_show": "表示",
            "c_rpm": "最高回転数 R.P.M",
            "c_rpm_avg": "平均回転数 R.P.M",
            "c_current": "安定値",
            "f_refresh": "更新",
            "ls_loading": "読み込み中…",
            "js": {
                "no_api": "データサービス未設定(管理者:GAS URL を設定してください)。",
                "uploading": "アップロードして検証中…",
                "up_ok": "アップロード完了、収録しました!",
                "up_dup": "この記録はすでにデータ庫にあります。",
                "up_err": "アップロード失敗",
                "err_network": "ネットワークエラー、後でお試しください。",
                "empty": "条件に合う記録がありません。",
                "loading": "読み込み中…",
                "preparing": "元ファイルを準備中…",
                "c_motor": "モーター",
                "c_owner": "共有者",
                "c_country": "国",
                "c_rpm": "最高回転数 R.P.M",
                "c_rpm_avg": "平均回転数 R.P.M",
                "c_current": "安定値",
                "c_date": "慣らし日",
                "anon": "匿名",
                "incomplete": "中断",
                "download": "ダウンロード",
                "count": "{shown} / {total} 件",
                "prev": "前へ",
                "next": "次へ"
            }
        }
    }
}


# keywords meta(按語言切分)
# 規則:
#   zh 頁:zh 原生 + en(品牌/技術詞)
#   en 頁:en 原生(品牌 + 技術 + 長尾)
#   ja 頁:ja 原生 + en(品牌/技術詞)
# 不跨字母系統混入(例如 ja 頁不放中文、zh 頁不放日文)避免稀釋語言信號
_KW_ZH_NATIVE = (
    "馬達磨合, 馬達磨合機, 四驅車馬達磨合, 迷你四驅車馬達磨合, 馬達磨合教學, "
    "田宮迷你四驅車, 迷你四驅車, 四驅車, 馬達測試, 馬達調校, "
    "馬達健康診斷, 洗馬達, 紅二馬達, 黑金剛, 馬達保護, "
    "過流保護, 電流急停, 安全保護機制, "
    "電磁干擾防護, 馬達燒毀防護, "
    "四驅車 馬達磨合, 田宮 馬達磨合, 四驅車 磨合方法"
)
_KW_EN = (
    "MotorLab, Mini 4WD, Hyper Dash, Plasma Dash, "
    "motor break-in, motor test, Tamiya Mini 4WD, "
    "overcurrent protection, motor safety, "
    "How to Break in Mini4WD Motors, DIY Mini4WD Motor Analyzer, "
    "Mini4WD RPM Benchmark and Analysis, Motor Health Monitoring Using RPM Telemetry"
)
_KW_JA_NATIVE = (
    "モーター慣らし, モーター慣らし機, ミニ四駆 モーター慣らし, ミニ四駆のモーター慣らし, "
    "モーターブレークイン, ミニ四駆, "
    "ミニ四駆 モーター 慣らし, タミヤ モーター 慣らし, "
    "モーター ブレークイン 方法, ミニ四駆 モーター チューニング"
)

KEYWORDS_BY_LANG = {
    "zh": _KW_ZH_NATIVE + ", " + _KW_EN,
    "en": _KW_EN,
    "ja": _KW_JA_NATIVE + ", " + _KW_EN,
}


# ============================================================
# 工具函式
# ============================================================
def extract_i18n(html):
    """從母版 HTML 抽出 i18n 物件,回傳 dict {lang: {key: text}}"""
    m = re.search(r'const i18n = (\{.*?\n  \});', html, re.DOTALL)
    if not m:
        raise RuntimeError("找不到 i18n 物件")
    # 用簡單轉換把 JS 物件變 JSON 可解析
    # 因 i18n 內含 HTML(可能有單引號問題),改用逐語言解析
    i18n_text = m.group(1)
    result = {}
    for lang in ("zh", "en", "ja"):
        # 抓 lang: { ... } 區塊
        lm = re.search(rf"\n    {lang}: \{{(.*?)\n    \}}", i18n_text, re.DOTALL)
        if not lm:
            continue
        block = lm.group(1)
        d = {}
        # 逐行抓 'key': 'value',
        for km in re.finditer(r"'([a-zA-Z0-9._]+)':\s*'((?:[^'\\]|\\.)*)'", block):
            key = km.group(1)
            val = km.group(2).replace("\\'", "'").replace('\\"', '"')
            d[key] = val
        result[lang] = d
    return result


def build_lang(src_html, lang, i18n):
    """產生指定語言的 HTML"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    seo = SEO[lang]
    zh_dict = i18n["zh"]
    lang_dict = i18n.get(lang, {})

    # --- 1. <html lang> ---
    soup.html["lang"] = cfg["html_lang"]

    # --- 2. 把所有 data-i18n 元素的文字寫死 ---
    for el in soup.select("[data-i18n]"):
        key = el.get("data-i18n")
        # 缺該語言 key 時 fallback 中文(教學文章 g1~g4)
        text = lang_dict.get(key) or zh_dict.get(key)
        if text is not None:
            # 用 html.parser 解析 HTML 片段(文字含 <sup>、<strong> 等)
            # 不用 lxml:新版 lxml 會把純文字片段自動包進 <p>,破壞 inline 結構
            frag = BeautifulSoup(text, "html.parser")
            el.clear()
            for child in list(frag.children):
                el.append(child)

    # --- 3. <title> ---
    if soup.title:
        soup.title.string = seo["title"]

    # --- 4. meta 標籤替換 ---
    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", seo["description"])
    set_meta("name", "keywords", KEYWORDS_BY_LANG[lang])
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:title", seo["og_title"])
    set_meta("property", "og:description", seo["og_desc"])
    set_meta("property", "og:url", cfg["url"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", seo["tw_title"])
    set_meta("name", "twitter:description", seo["tw_desc"])

    # og:locale:alternate(列出其他語言)
    alt_locales = [LANGS[l]["og_locale"] for l in LANGS if l != lang]
    existing_alt = soup.find_all("meta", {"property": "og:locale:alternate"})
    for i, tag in enumerate(existing_alt):
        if i < len(alt_locales):
            tag["content"] = alt_locales[i]
        else:
            tag.decompose()
    # 補足不夠的
    if len(existing_alt) < len(alt_locales) and existing_alt:
        anchor = existing_alt[-1]
        for loc in alt_locales[len(existing_alt):]:
            new = soup.new_tag("meta", attrs={"property": "og:locale:alternate", "content": loc})
            anchor.insert_after(new)
            anchor = new

    # --- 5. canonical ---
    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = cfg["url"]

    # --- 6. hreflang(三向互指 + x-default) ---
    for tag in soup.find_all("link", {"rel": "alternate"}):
        hl = tag.get("hreflang")
        if hl == "zh-TW":
            tag["href"] = LANGS["zh"]["url"]
        elif hl == "en":
            tag["href"] = LANGS["en"]["url"]
        elif hl == "ja":
            tag["href"] = LANGS["ja"]["url"]
        elif hl == "x-default":
            # x-default = 非中/日語系的 fallback → 指英文版(國際通用)
            tag["href"] = LANGS["en"]["url"]

    # --- 7. favicon / manifest 路徑改絕對路徑(子目錄也能正確載入) ---
    for tag in soup.find_all("link"):
        href = tag.get("href", "")
        if href.startswith("/") and not href.startswith("//"):
            pass  # 已是絕對路徑,OK

    # --- 7c. 內部跨頁連結(nav 的 data-syslink)改寫成對應語言的 URL ---
    # 母版寫 zh 絕對路徑;en/ja 首頁要連到 /en/.. 、/ja/.. 的同頁
    sys_prefix = "" if lang == "zh" else f"/{lang}"
    sys_href = f"{sys_prefix}/{SYSTEM.get('type', 'system')}/{SYSTEM['slug']}/"
    for a in soup.select("a[data-syslink]"):
        a["href"] = sys_href
        del a["data-syslink"]

    # --- 7d. 內部跨頁連結(nav 的 data-lablink)改寫成對應語言的 URL ---
    # /lab/ 全球磨合資料平台(LAB_UPLOAD_PLAN);頂層 /lab/,各語言加前綴
    lab_prefix = "" if lang == "zh" else f"/{lang}"
    lab_href = f"{lab_prefix}/lab/"
    for a in soup.select("a[data-lablink]"):
        a["href"] = lab_href
        del a["data-lablink"]

    # --- 7e. 內部跨頁連結(nav 的 data-manuallink)改寫成對應語言的 URL ---
    # /docs/user-manual/ 使用者手冊(D23 docs 分類);各語言加前綴
    manual_href = f"{lab_prefix}/docs/{MANUAL['slug']}/"
    for a in soup.select("a[data-manuallink]"):
        a["href"] = manual_href
        del a["data-manuallink"]

    # --- 7f. 內部跨頁連結(footer 的 data-verifylink)改寫成對應語言的 /verify/ ---
    verify_href = f"{lab_prefix}/verify/"
    for a in soup.select("a[data-verifylink]"):
        a["href"] = verify_href
        del a["data-verifylink"]
    # 「關於 MotorLab」頁的入口(頁尾 + 首頁 #about 區塊結尾,工單 #37-4)
    for a in soup.select("a[data-aboutlink]"):
        a["href"] = f"{lab_prefix}/about/"
        del a["data-aboutlink"]

    # --- 7g. 內部跨頁連結(hero 的 data-presalelink)改寫成對應語言的 /presale/ ---
    presale_href = f"{lab_prefix}/presale/"
    for a in soup.select("a[data-presalelink]"):
        a["href"] = presale_href
        del a["data-presalelink"]

    # --- 7h. hero 的 data-demolink:線上體驗 /demo/(工單 #26/#27)---
    # /demo/index.html、/en/demo/index.html、/ja/demo/index.html(外框頁)與 /demo/app.html(互動頁)是韌體側建置腳本產出的,本腳本不產生也不改寫它。
    # 工單 #32:三語外框頁各一個靜態檔(/demo/、/en/demo/、/ja/demo/),可被收錄;入口不再連 ?lang= 網址。
    demo_href = f"{lab_prefix}/demo/"
    for a in soup.select("a[data-demolink]"):
        a["href"] = demo_href
        del a["data-demolink"]

    # --- 8. 語言切換:button → a 連結 ---
    lang_switch = soup.find("div", class_="lang-switch")
    if lang_switch:
        lang_switch.clear()
        labels = {"zh": "中", "en": "EN", "ja": "JP"}
        for l in ("zh", "en", "ja"):
            a = soup.new_tag("a", href=LANGS[l]["dir_prefix"])
            a["class"] = "lang-btn active" if l == lang else "lang-btn"
            a.string = labels[l]
            lang_switch.append(a)

    # --- 9. JSON-LD 的 url / inLanguage / description 更新 ---
    ld_desc_by_type = {
        "Organization": seo["ld_org_desc"],
        "WebSite": seo["ld_site_desc"],
        "SoftwareApplication": seo["ld_app_desc"],
    }
    existing_ld_scripts = soup.find_all("script", {"type": "application/ld+json"})
    for script in existing_ld_scripts:
        try:
            data = json.loads(script.string)
        except (json.JSONDecodeError, TypeError):
            continue
        if "url" in data:
            data["url"] = cfg["url"]
        if "inLanguage" in data:
            data["inLanguage"] = cfg["html_lang"]
        # 翻譯 description(避免 en/ja 頁面 JSON-LD 出現中文)
        type_ = data.get("@type")
        if type_ in ld_desc_by_type and "description" in data:
            data["description"] = ld_desc_by_type[type_]
        # 功能清單換成該語言(工單 #37-3a);zh 沒有設定 → 沿用母版
        if type_ == "SoftwareApplication" and seo.get("ld_feature_list"):
            data["featureList"] = seo["ld_feature_list"]
        script.string = json.dumps(data, ensure_ascii=False, indent=2)

    # --- 9b. AI / Search visibility schemas(FAQPage + ItemList)---
    # 純隱形,只進 JSON-LD,visible UI 完全不變
    # 讓 Google Rich Results / Bing / Perplexity / ChatGPT Search 可直接
    # 抽取 FAQ 與 Gen1-Gen5 馬達調校世代分類中 MotorLab 的位置
    anchor = existing_ld_scripts[-1] if existing_ld_scripts else None

    def _append_ld_script(data: dict) -> None:
        new_script = soup.new_tag("script", attrs={"type": "application/ld+json"})
        new_script.string = json.dumps(data, ensure_ascii=False, indent=2)
        nonlocal anchor
        if anchor is not None:
            anchor.insert_after(new_script)
        else:
            soup.head.append(new_script)
        anchor = new_script

    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "inLanguage": cfg["html_lang"],
        "mainEntity": [
            {
                "@type": "Question",
                "name": q["q"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": q["a"],
                },
            }
            for q in FAQ[lang]
        ],
    }
    _append_ld_script(faq_schema)

    gc = GEN_COMPARISON[lang]
    itemlist_schema = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": gc["name"],
        "description": gc["description"],
        "inLanguage": cfg["html_lang"],
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "numberOfItems": len(gc["items"]),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "Thing",
                    "name": it["name"],
                    "description": it["description"],
                    **(
                        {"url": cfg["url"]}
                        if it["name"].startswith("Gen5") or "Gen5" in it["name"]
                        else {}
                    ),
                },
            }
            for i, it in enumerate(gc["items"])
        ],
    }
    _append_ld_script(itemlist_schema)

    # --- 9c. 首頁 #guides 卡片化(三語通用,獨立教學頁的對應 hub)---
    _transform_guides_to_cards(soup, lang)

    # --- 10. 移除母版的語言切換 JS(改用 a 連結後不需要)---
    # 保留其他 JS,只把 applyLang/i18n 相關移除可選 — 這裡保留以降低風險,
    # 但把進站自動套用改為不執行(各檔案已是該語言)
    # 簡單做法:i18n 物件與 applyLang 仍在,但移除「進站偵測」那行
    html_out = str(soup)
    # 移除進站自動套用(避免又跑回偵測語言)
    html_out = html_out.replace(
        "  // 進站時套用偵測 / 記憶的語言\n  applyLang(resolveInitialLang());",
        "  // 各語言版本為獨立檔案,不需進站自動切換"
    )
    return html_out


# ============================================================
# 首頁 #guides 區段 → 3 個大 hub 入口卡片(A 案,D27)
# 不在首頁列文章 cards;使用者點 hub 卡進入對應的 hub 頁(/guides/, /benchmarks/, /methodology/)
# ============================================================
def _transform_guides_to_cards(soup, lang):
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    ui = UI_STRINGS[lang]

    # 找 guides-grid(原本含 9 個 article),整塊換成 hub-cards 容器
    grid = soup.find("div", class_="guides-grid")
    if grid is None:
        return
    parent = grid.parent
    grid_index = list(parent.contents).index(grid)
    grid.extract()  # 砍掉原本 9 個 article guide-article(連同容器)

    hub_cards = soup.new_tag("div", attrs={"class": "hub-cards"})
    for h in HUBS:
        hub_slug = h["slug"]
        if lang not in h["i18n"]:
            continue
        h_i18n = h["i18n"][lang]
        card = soup.new_tag("a", attrs={
            "class": "hub-card",
            "href": f"{lang_prefix}/{hub_slug}/",
        })
        # tag(slug 大寫,brand-neutral,跨語言通用)
        tag = soup.new_tag("span", attrs={"class": "hub-card-tag"})
        tag.string = hub_slug.upper()
        card.append(tag)
        # 標題(用 bc_section label,例如「教學」)
        title = soup.new_tag("h3", attrs={"class": "hub-card-title"})
        title.string = ui["bc_section"].get(hub_slug, h_i18n["h1"])
        card.append(title)
        # 描述(用 hub.i18n.lead)
        desc = soup.new_tag("p", attrs={"class": "hub-card-desc"})
        desc_frag = BeautifulSoup(h_i18n["lead"], "html.parser")
        for child in list(desc_frag.children):
            desc.append(child)
        card.append(desc)
        # 文章數(例如「3 篇文章 →」)
        meta = soup.new_tag("div", attrs={"class": "hub-card-meta"})
        n = len(h["include"])
        meta.string = ui["hub_count"].format(n=n)
        card.append(meta)
        hub_cards.append(card)

    parent.insert(grid_index, hub_cards)


# ============================================================
def _fix_footer_verify(footer_el, lang, i18n=None):
    """獨立頁沿用母版 footer(原樣搬入,不經 build_lang)。這裡做兩件事:
    (1) 把 data-verifylink 連結改寫成對應語言的 /verify/ 並清掉屬性,避免屬性
        外洩與 en/ja 頁連到中文 /verify/;
    (2) 依 i18n 翻譯 footer 內的 data-i18n 文字(tagline / trademark / verify)。
        獨立頁不含 i18n dict、不跑前端翻譯,若不在這裡翻,en/ja 子頁的商標與
        免責聲明會留在中文母版文字(法律聲明語言錯誤)。"""
    if footer_el is None:
        return
    prefix = "" if lang == "zh" else f"/{lang}"
    for a in footer_el.select("a[data-verifylink]"):
        a["href"] = f"{prefix}/verify/"
        del a["data-verifylink"]
    for a in footer_el.select("a[data-aboutlink]"):
        a["href"] = f"{prefix}/about/"
        del a["data-aboutlink"]
    # 文字翻譯:zh 為母版原文不需動;en/ja 依 dict 覆寫
    if i18n and lang != "zh":
        table = i18n.get(lang, {})
        for el in footer_el.select("[data-i18n]"):
            txt = table.get(el.get("data-i18n"))
            if txt:
                el.clear()
                el.append(BeautifulSoup(txt, "html.parser"))


# 獨立教學分頁產生器:/guides/<slug>/index.html
# 完全沿用首頁的 <head> + <style>(視覺一致),body 換成 guide layout
# ============================================================
def build_guide_page(slug, lang, src_html, i18n, guide_cfg):
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    g_i18n = guide_cfg["i18n"][lang]
    ui = UI_STRINGS[lang]
    article_type = guide_cfg.get("type", "guides")
    section_label = ui["bc_section"].get(article_type, ui["bc_guides"])
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/{article_type}/{slug}/"
    home_url = f"{SITE}{lang_prefix}/"

    # 1. <html lang>
    soup.html["lang"] = cfg["html_lang"]

    # 2. i18n fill (走完整流程以確保 footer 等共用元件正確)
    lang_dict = i18n.get(lang, {})
    zh_dict = i18n["zh"]
    for el in soup.select("[data-i18n]"):
        key = el.get("data-i18n")
        text = lang_dict.get(key) or zh_dict.get(key)
        if text is not None:
            frag = BeautifulSoup(text, "html.parser")
            el.clear()
            for child in list(frag.children):
                el.append(child)

    # 3. 找到目標教學 article (透過 .guide-tag 的 data-i18n key prefix)
    target_article = None
    for art in soup.select("article.guide-article"):
        tag_el = art.select_one(".guide-tag")
        if tag_el and tag_el.get("data-i18n", "").startswith(guide_cfg["key"] + "."):
            target_article = art.extract()
            break
    if target_article is None:
        raise RuntimeError(f"找不到教學 article: key={guide_cfg['key']}")

    # 3a. 內文放在 articles_data.py 的文章:把該語言的內文填進容器
    body_box = target_article.select_one("[data-article-body]")
    if body_box is not None:
        body_html = ARTICLE_BODIES[body_box["data-article-body"]][lang]
        body_box.clear()
        for child in list(BeautifulSoup(body_html, "html.parser").children):
            body_box.append(child)
        del body_box["data-article-body"]

    # 3b. 獨立頁面把文章標題從 <h3> 升級成 <h1>(SEO:每頁應有單一 H1)
    # 母版維持 <h3> 因為它在首頁 card grid 是次級標題;build_guide_page 在
    # 抽出來變成獨立頁時必須是 <h1>(Bing/Google 都把缺 H1 列為警告)
    title_h3 = target_article.find("h3")
    if title_h3 is not None:
        title_h3.name = "h1"

    # 3b-2. 章節小標 <h4> → <h2>(SEO:獨立頁標題層級應為 h1→h2,不可從 h1 直接跳到 h4)
    #       母版文章內 <h4> 沿用首頁 card 視覺;抽成獨立頁後,各章節即 H1 之下的主段落 → 應為 H2。
    #       文章內 h4 皆為同級章節(無巢狀,見 HANDOFF 結構),故一律升 h2。
    #       CSS .guide-article h2 已對齊原 h4 樣式(index.src.html),視覺零變動。
    for sec_h4 in target_article.find_all("h4"):
        sec_h4.name = "h2"

    # 3c. 在 H1 後插入作者署名(MotorLab Team,三語對應 byline 文字)
    #     僅獨立頁顯示,首頁 card 不顯示(card 結構只保留 tag/h3/lead)
    if title_h3 is not None:
        byline = soup.new_tag("p", attrs={"class": "guide-byline"})
        byline.string = ui["byline"]
        title_h3.insert_after(byline)
        # 發表 / 最後更新 日期(更新僅在有異動使用者可見內容時顯示,≠ 發表日才呈現)
        pub = guide_cfg.get("published")
        upd = guide_cfg.get("updated")
        if pub:
            date_p = soup.new_tag("p", attrs={"class": "guide-dates"})
            date_txt = f'{ui["date_pub"]} {pub}'
            if upd and upd != pub:
                date_txt += f'　·　{ui["date_upd"]} {upd}'
            date_p.string = date_txt
            byline.insert_after(date_p)

    # 4. 保留 footer
    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    # 5. 砍掉現有 JSON-LD 與 hreflang(加 guide 專用的)
    for s in soup.find_all("script", {"type": "application/ld+json"}):
        s.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    # 6. <title> / meta / canonical
    if soup.title:
        soup.title.string = g_i18n["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", g_i18n["description"])
    # keywords:zh/ja 頁附加 en 版關鍵字(品牌與技術詞跨語言通用),en 頁不附加避免重複
    guide_kw = g_i18n["keywords"]
    #   kw_exact:稿件指定關鍵字要逐字(工單 #36)→ 不附加
    if lang != "en" and "en" in guide_cfg["i18n"] and not guide_cfg.get("kw_exact"):
        guide_kw = guide_kw + ", " + guide_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", guide_kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "article")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", g_i18n["title"])
    set_meta("property", "og:description", g_i18n["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", g_i18n["title"])
    set_meta("name", "twitter:description", g_i18n["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    # 7. hreflang 三向互指 + x-default(三語版 URL 用文章 type)
    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_attr = hl_cfg["html_lang"]
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        hl_url = f"{SITE}{hl_prefix}/{article_type}/{slug}/"
        link = soup.new_tag("link", attrs={"rel": "alternate", "hreflang": hl_attr, "href": hl_url})
        head.append(link)
    # x-default = 非中/日語系的 fallback → 指英文版(國際通用)
    link = soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default",
        "href": f"{SITE}/en/{article_type}/{slug}/",
    })
    head.append(link)

    # 8. Article + BreadcrumbList JSON-LD
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": g_i18n["h1_for_ld"],
        "description": g_i18n["description"],
        "keywords": g_i18n["keywords"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        "datePublished": guide_cfg.get("published"),
        "dateModified": guide_cfg.get("updated") or guide_cfg.get("published"),
        "author": {"@type": "Organization", "name": "MotorLab Team", "url": SITE + "/"},
        "publisher": {
            "@type": "Organization",
            "@id": SITE + "/#organization",
            "name": "MotorLab",
            "logo": {"@type": "ImageObject", "url": f"{SITE}/favicon-192.png", "width": 192, "height": 192},
        },
        "image": f"{SITE}/og-image.png",
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": section_label, "item": f"{home_url}#guides"},
            {"@type": "ListItem", "position": 3, "name": g_i18n["breadcrumb"], "item": page_url},
        ],
    }
    for data in (article_ld, breadcrumb_ld):
        s = soup.new_tag("script", attrs={"type": "application/ld+json"})
        s.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(s)

    # 9. 換 <body>
    soup.body.clear()
    soup.body["class"] = "guide-page"

    # 9a. minimal sticky nav(語言對應的 home URL)
    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    # 9b. main(breadcrumb + article + pagination + GitHub link)
    main_el = soup.new_tag("main")
    container = soup.new_tag("div", attrs={"class": "container"})

    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<a href="{home_url}#guides">{section_label}</a><span class="sep">/</span>'
        f'<span class="current">{g_i18n["breadcrumb"]}</span>'
        f'</nav>'
    )
    container.append(BeautifulSoup(bc_html, "html.parser"))
    container.append(target_article)

    # Pagination(連結用對應語言的 breadcrumb 名稱)
    idx = next((i for i, g in enumerate(GUIDES) if g["key"] == guide_cfg["key"]), -1)
    prev_g = GUIDES[idx - 1] if idx > 0 else None
    next_g = GUIDES[idx + 1] if idx < len(GUIDES) - 1 else None

    def _link_cell(g, label, css_class):
        if g is None:
            return (
                f'<div class="{css_class}"><span class="label">{label}</span>'
                f'<span class="disabled">—</span></div>'
            )
        # 若目的 guide 沒有該語言翻譯,fallback 到 zh
        g_label = g["i18n"].get(lang, g["i18n"]["zh"])["breadcrumb"]
        g_type = g.get("type", "guides")
        return (
            f'<div class="{css_class}">'
            f'<a href="{lang_prefix}/{g_type}/{g["slug"]}/">'
            f'<span class="label">{label}</span><span>{g_label}</span>'
            f'</a></div>'
        )

    pag_html = (
        '<div class="guide-pagination">'
        + _link_cell(prev_g, ui["prev"], "left")
        + f'<div class="center"><a href="{home_url}#guides">'
          f'<span class="label">︿</span><span>{ui["home_label"]}</span></a></div>'
        + _link_cell(next_g, ui["next"], "right")
        + '</div>'
    )
    container.append(BeautifulSoup(pag_html, "html.parser"))

    main_el.append(container)
    soup.body.append(main_el)

    # 9c. footer
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    return str(soup)


# ============================================================
# Hub 頁面產生器:/{lang_prefix}/{hub_slug}/index.html
#   列出該 hub include 的所有 article 卡片(連結到文章實體 URL)
#   完全沿用 .guide-page CSS,layout 與 guide-page 一致
# ============================================================
def _card_for_guide_on_hub(soup, src_html, i18n, guide_cfg, lang):
    """產生 hub 頁面上某篇 guide 的 card(同 _transform_guides_to_cards 的單張)"""
    cfg = LANGS[lang]
    lang_dict = i18n.get(lang, {})
    zh_dict = i18n["zh"]
    g_key = guide_cfg["key"]
    g_i18n = guide_cfg["i18n"].get(lang, guide_cfg["i18n"]["zh"])
    article_type = guide_cfg.get("type", "guides")
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    href = f"{lang_prefix}/{article_type}/{guide_cfg['slug']}/"

    # 從來源裡找該 guide 的 article block,抽出 tag/h3/lead 三段
    fresh = BeautifulSoup(src_html, "lxml")
    for el in fresh.select("[data-i18n]"):
        key = el.get("data-i18n")
        if not key.startswith(g_key + "."):
            continue
        text = lang_dict.get(key) or zh_dict.get(key)
        if text is not None:
            frag = BeautifulSoup(text, "html.parser")
            el.clear()
            for child in list(frag.children):
                el.append(child)

    target = None
    for art in fresh.select("article.guide-article"):
        t = art.select_one(".guide-tag")
        if t and t.get("data-i18n", "").startswith(g_key + "."):
            target = art
            break
    if target is None:
        return None

    # 新組裝 card(tag + h3 + lead + read-more link)— 都用 soup 的 builder
    new_card = soup.new_tag("article", attrs={"class": "guide-article"})
    for sel in (".guide-tag", "h3", ".guide-lead"):
        node = target.select_one(sel)
        if node is not None:
            frag = BeautifulSoup(str(node), "html.parser")
            # 拆掉 lead/標題內的內嵌連結,只留文字:文章內的相對連結(如 ../slug/)
            # 在 hub 層級會解析到錯誤路徑(見 g18 → root 404);read-more 連結另外加。
            for a in frag.find_all("a"):
                a.unwrap()
            new_card.append(frag)
    link = soup.new_tag("a", attrs={"class": "guide-card-link", "href": href})
    link.string = UI_STRINGS[lang]["read_more"]
    new_card.append(link)
    return new_card


def build_hub_page(hub_cfg, lang, src_html, i18n):
    """產生 hub 索引頁(/{lang_prefix}/{hub_slug}/index.html)"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    slug = hub_cfg["slug"]
    h_i18n = hub_cfg["i18n"][lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/{slug}/"
    home_url = f"{SITE}{lang_prefix}/"
    section_label = ui["bc_section"].get(slug, slug)
    kb_label = ui["bc_section"]["knowledge_base"]

    # 1. <html lang>
    soup.html["lang"] = cfg["html_lang"]

    # 2. 砍現有 JSON-LD 與 hreflang
    for s in soup.find_all("script", {"type": "application/ld+json"}):
        s.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    # 3. 留 footer,清掉 body 其他
    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    # 4. <title> / meta / canonical
    if soup.title:
        soup.title.string = h_i18n["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", h_i18n["description"])
    # zh/ja 頁附加 en keywords(品牌通用)
    kw = h_i18n["keywords"]
    if lang != "en" and "en" in hub_cfg["i18n"]:
        kw = kw + ", " + hub_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", h_i18n["title"])
    set_meta("property", "og:description", h_i18n["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", h_i18n["title"])
    set_meta("name", "twitter:description", h_i18n["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    # 5. hreflang 三向 + x-default
    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        hl_url = f"{SITE}{hl_prefix}/{slug}/"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": hl_url
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/{slug}/"
    }))

    # 6. JSON-LD: CollectionPage + BreadcrumbList + ItemList
    items_for_ld = []
    for g_key in hub_cfg["include"]:
        g_cfg = next((g for g in GUIDES if g["key"] == g_key), None)
        if g_cfg is None:
            continue
        g_lang = g_cfg["i18n"].get(lang, g_cfg["i18n"]["zh"])
        g_type = g_cfg.get("type", "guides")
        g_url = f"{SITE}{lang_prefix}/{g_type}/{g_cfg['slug']}/"
        items_for_ld.append({
            "@type": "ListItem",
            "position": len(items_for_ld) + 1,
            "url": g_url,
            "name": g_lang.get("h1_for_ld", g_lang["title"]),
        })

    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": h_i18n["title"],
        "description": h_i18n["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items_for_ld),
            "itemListElement": items_for_ld,
        },
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": kb_label, "item": f"{home_url}#guides"},
            {"@type": "ListItem", "position": 3, "name": section_label, "item": page_url},
        ],
    }
    for data in (collection_ld, breadcrumb_ld):
        s = soup.new_tag("script", attrs={"type": "application/ld+json"})
        s.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(s)

    # 7. <body>:nav + breadcrumb + h1 + lead + cards grid + footer
    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")
    container = soup.new_tag("div", attrs={"class": "container"})

    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<a href="{home_url}#guides">{kb_label}</a><span class="sep">/</span>'
        f'<span class="current">{section_label}</span>'
        f'</nav>'
    )
    container.append(BeautifulSoup(bc_html, "html.parser"))

    # Hub header(h1 + lead)
    header = soup.new_tag("div", attrs={"class": "hub-header"})
    h1 = soup.new_tag("h1")
    h1.string = h_i18n["h1"]
    header.append(h1)
    lead = soup.new_tag("p", attrs={"class": "hub-lead"})
    lead_frag = BeautifulSoup(h_i18n["lead"], "html.parser")
    for child in list(lead_frag.children):
        lead.append(child)
    header.append(lead)
    container.append(header)

    # 卡片網格
    grid = soup.new_tag("div", attrs={"class": "guides-grid"})
    for g_key in hub_cfg["include"]:
        g_cfg = next((g for g in GUIDES if g["key"] == g_key), None)
        if g_cfg is None:
            continue
        card = _card_for_guide_on_hub(soup, src_html, i18n, g_cfg, lang)
        if card is not None:
            grid.append(card)
    container.append(grid)

    main_el.append(container)
    soup.body.append(main_el)

    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    return str(soup)


# ============================================================
# 商品外觀頁產生器:/{lang_prefix}/system/<slug>/index.html
#   圖文展示頁(hero + 設計語言 + 特色 + gallery + 尺寸),內容全部來自 SYSTEM config。
#   沿用母版 <head>/<style> 與 .guide-page 的 guide-nav / breadcrumb / footer。
# ============================================================
def build_system_page(sys_cfg, lang, src_html, i18n):
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    slug = sys_cfg["slug"]
    page_type = sys_cfg.get("type", "system")
    s = sys_cfg["i18n"][lang]
    imgs = sys_cfg["images"]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/{page_type}/{slug}/"
    home_url = f"{SITE}{lang_prefix}/"

    # 1. <html lang>
    soup.html["lang"] = cfg["html_lang"]

    # 2. 砍現有 JSON-LD 與 hreflang(加本頁專用的)
    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    # 3. 留 footer(含 D10 商標聲明),清掉 body 其他
    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    # 4. <title> / meta / canonical
    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    kw = s["keywords"]
    if lang != "en" and "en" in sys_cfg["i18n"]:
        kw = kw + ", " + sys_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    # 5. hreflang 三向 + x-default
    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        hl_url = f"{SITE}{hl_prefix}/{page_type}/{slug}/"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": hl_url
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/{page_type}/{slug}/"
    }))

    # 6. JSON-LD: WebPage(primaryImageOfPage)+ BreadcrumbList
    webpage_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": s["h1_for_ld"],
        "description": s["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
        "primaryImageOfPage": {"@type": "ImageObject", "url": SITE + imgs["hero"]},
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": s["breadcrumb"], "item": page_url},
        ],
    }
    for data in (webpage_ld, breadcrumb_ld):
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    # 7. <body>:nav + hero + 設計語言 + 特色 + gallery + 尺寸 + footer
    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")

    # 7a. Hero(breadcrumb + h1 + p + chips + 立體圖)
    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span>'
        f'</nav>'
    )
    chips_html = "".join(f'<span class="sys-chip">{c}</span>' for c in s["chips"])
    hero_html = (
        f'<section class="sys-hero"><div class="container">{bc_html}'
        f'<div class="sys-hero-grid"><div>'
        f'<div class="sys-eyebrow">{s["eyebrow"]}</div>'
        f'<h1 class="sys-hero-title">{s["hero_title"]}</h1>'
        f'<p class="sys-hero-p">{s["hero_p"]}</p>'
        f'<div class="sys-chips">'
        f'<span class="sys-chip m1">M1</span><span class="sys-chip pro">PRO</span>{chips_html}'
        f'</div></div>'
        f'<div class="sys-panel"><img src="{imgs["hero"]}" alt="{s["h1_for_ld"]}"></div>'
        f'</div></div></section>'
    )
    main_el.append(BeautifulSoup(hero_html, "html.parser"))

    # 7b. 設計語言
    dl_html = (
        f'<section class="sys-section"><div class="container">'
        f'<div class="sys-eyebrow">{s["dl_eyebrow"]}</div>'
        f'<h2 class="sys-h2">{s["dl_h2"]}</h2>'
        f'<p class="sys-lead">{s["dl_p"]}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(dl_html, "html.parser"))

    # 7c. 外觀特色
    fcards = ""
    for i, f in enumerate(s["features"], 1):
        dot = f'<span class="sys-dot {f["dot"]}"></span>' if f["dot"] else ""
        fcards += (
            f'<div class="sys-fcard"><div class="sys-num">{i:02d}</div>'
            f'<h3>{dot}{f["t"]}</h3><p>{f["d"]}</p></div>'
        )
    feat_html = (
        f'<section class="sys-section sys-band"><div class="container">'
        f'<div class="sys-eyebrow">{s["feat_eyebrow"]}</div>'
        f'<h2 class="sys-h2">{s["feat_h2"]}</h2>'
        f'<p class="sys-lead">{s["feat_lead"]}</p>'
        f'<div class="sys-feature-grid">{fcards}</div>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(feat_html, "html.parser"))

    # 7d. 多角度 gallery
    gitems = ""
    for img, cap in zip(imgs["gallery"], s["gallery_caps"]):
        gitems += (
            f'<div class="sys-gitem"><div class="sys-panel"><img src="{img}" alt="{cap["b"]}"></div>'
            f'<div class="sys-cap"><b>{cap["b"]} <span>{cap["tag"]}</span></b>{cap["d"]}</div></div>'
        )
    gal_html = (
        f'<section class="sys-section"><div class="container">'
        f'<div class="sys-eyebrow">{s["gal_eyebrow"]}</div>'
        f'<h2 class="sys-h2">{s["gal_h2"]}</h2>'
        f'<div class="sys-gallery-grid">{gitems}</div>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(gal_html, "html.parser"))

    # 7e. 尺寸與結構
    drows = ""
    for r in s["dim_rows"]:
        unit = f' <small>{r["u"]}</small>' if r["u"] else ""
        drows += (
            f'<div class="sys-dim-row"><span class="k">{r["k"]}</span>'
            f'<span class="v">{r["v"]}{unit}</span></div>'
        )
    dim_html = (
        f'<section class="sys-section sys-band"><div class="container">'
        f'<div class="sys-eyebrow">{s["dim_eyebrow"]}</div>'
        f'<h2 class="sys-h2">{s["dim_h2"]}</h2>'
        f'<p class="sys-lead">{s["dim_lead"]}</p>'
        f'<div class="sys-dim-wrap">'
        f'<div class="sys-panel"><img src="{imgs["dimensions"]}" alt="{s["dim_h2"]}"></div>'
        f'<div class="sys-dim-specs">{drows}</div>'
        f'</div></div></section>'
    )
    main_el.append(BeautifulSoup(dim_html, "html.parser"))

    soup.body.append(main_el)
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    return str(soup)


# ============================================================
# /lab/ 全球磨合資料平台:內嵌 app JS(__佔位__ 由 build_lab_page 取代)
#   後端 API 是 Google Apps Script(見 docs repo gas/Code.gs)。
#   上傳走 base64 + text/plain(規避 GAS CORS preflight);下載 passthrough。
# ============================================================
LAB_APP_JS = r"""
(function () {
  var API = "__API_URL__";
  var T = __I18N_JSON__;
  function $(id) { return document.getElementById(id); }
  function hasApi() { return API && API.indexOf("PUT_") !== 0; }
  function apiq(qs) { return API + (API.indexOf("?") < 0 ? "?" : "&") + qs; }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function fmtNum(n) {
    if (n === "" || n == null || isNaN(n)) return "—";
    return Number(n).toLocaleString();
  }
  // 穩定值:轉速模式(drive_mode=1)的穩定值是 mV → 顯示成 V;電壓模式是 mA。
  function fmtStable(it) {
    var v = it.stable_current_overall;
    if (v === "" || v == null || isNaN(v)) return "—";
    v = Number(v);
    if (String(it.drive_mode) === "1") return (v / 1000).toFixed(2) + " V";  // mV → V
    return fmtNum(v) + " mA";
  }
  // 可排序欄位 → 取值函式(數值欄轉 Number,日期欄按字串)
  var SORT_GETTERS = {
    rpm_max_overall: function (it) { return Number(it.rpm_max_overall) || 0; },
    rpm_avg_overall: function (it) { return Number(it.rpm_avg_overall) || 0; },
    stable_current_overall: function (it) { return Number(it.stable_current_overall) || 0; }
  };
  var sortKey = "";   // 目前排序欄位(空 = 不排序,維持後端「新到舊」),由下拉選單驅動
  var sortDir = -1;   // 1 升冪 / -1 降冪
  var page = 1;       // 目前頁碼(1-based)
  var lastFiltered = [];  // 最近一次篩選+排序後的完整結果(供翻頁用)

  function render(items) {
    var box = $("lab-results");
    if (!box) return;
    if (!items || !items.length) { box.innerHTML = '<p class="lab-muted">' + esc(T.empty) + "</p>"; return; }
    var h = '<table class="lab-table"><thead><tr>' +
      "<th>" + esc(T.c_motor) + "</th><th>" + esc(T.c_owner) + "</th><th>" + esc(T.c_country) +
      "</th><th>" + esc(T.c_rpm) + "</th><th>" + esc(T.c_rpm_avg) + "</th><th>" + esc(T.c_current) +
      "</th><th>" + esc(T.c_date) + "</th></tr></thead><tbody>";
    items.forEach(function (it) {
      var owner = (it.owner_name && it.owner_name !== "--") ? it.owner_name : T.anon;
      var country = (it.owner_country && it.owner_country !== "--") ? it.owner_country : "—";
      var date = String(it.timestamp_start || "").replace("T", " ").slice(0, 16);
      var comp = (it.completed === true || it.completed === "true");
      var badge = comp ? "" : ' <span class="lab-tag-warn">' + esc(T.incomplete) + "</span>";
      h += "<tr><td><b>" + esc(it.motor_model || "—") + "</b>" + badge +
        '<div class="lab-sub">' + esc(it.user_label || "") + "</div></td>" +
        "<td>" + esc(owner) + "</td><td>" + esc(country) + "</td>" +
        '<td class="lab-mono">' + fmtNum(it.rpm_max_overall) + "</td>" +
        '<td class="lab-mono">' + fmtNum(it.rpm_avg_overall) + "</td>" +
        '<td class="lab-mono">' + fmtStable(it) + "</td>" +
        '<td class="lab-mono">' + esc(date) + "</td></tr>";
    });
    box.innerHTML = h + "</tbody></table>";
  }

  var ALL = [];  // 後端抓回的全量紀錄(快取),篩選/排序/分頁在前端即時做(方案 B)

  function applyFilter() {
    page = 1;  // 任何篩選/排序/筆數變更都回到第 1 頁
    var m = (($("lab-f-motor") || {}).value || "").trim().toLowerCase();
    var c = (($("lab-f-country") || {}).value || "").trim().toLowerCase();
    var cp = ($("lab-f-completed") || {}).value || "";
    var md = ($("lab-f-mode") || {}).value || "";   // 模式:voltage / speed / 空=全部
    // 排序下拉:值格式 "key|dir"(dir = 1 升 / -1 降);空 = 不排序
    var sv = ($("lab-f-sort") || {}).value || "";
    if (sv) { var parts = sv.split("|"); sortKey = parts[0]; sortDir = (parts[1] === "1") ? 1 : -1; }
    else { sortKey = ""; }
    var out = ALL.filter(function (it) {
      if (m && String(it.motor_model || "").toLowerCase() !== m) return false;  // 下拉:精確相等
      if (c && String(it.owner_country || "").toLowerCase().indexOf(c) < 0) return false;  // 國家:子字串
      if (cp) {
        var done = (it.completed === true || it.completed === "true");
        if (cp === "true" && !done) return false;
        if (cp === "false" && done) return false;
      }
      if (md) {
        var isSpeed = (String(it.drive_mode) === "1");  // 轉速模式
        if (md === "speed" && !isSpeed) return false;
        if (md === "voltage" && isSpeed) return false;
      }
      return true;
    });
    // 排序(若有選欄位);否則維持後端回傳順序(新到舊)
    if (sortKey && SORT_GETTERS[sortKey]) {
      var get = SORT_GETTERS[sortKey];
      out.sort(function (a, b) { return (get(a) - get(b)) * sortDir; });
    }
    lastFiltered = out;
    renderPage();
  }

  // 依目前 page + 顯示筆數切頁渲染 + 更新計數 + 翻頁列
  function renderPage() {
    var out = lastFiltered;
    var total = out.length;
    var size = parseInt(($("lab-f-pagesize") || {}).value, 10) || 10;
    var pages = Math.max(1, Math.ceil(total / size));
    if (page > pages) page = pages;
    if (page < 1) page = 1;
    var start = (page - 1) * size;
    var shown = out.slice(start, start + size);
    render(shown);
    var cnt = $("lab-count");
    if (cnt) {
      // 顯示「目前頁區間 / 總數」,例:11–20 / 50
      var from = total ? start + 1 : 0;
      var to = start + shown.length;
      cnt.textContent = T.count.replace("{shown}", from + "–" + to).replace("{total}", total);
    }
    renderPager(pages);
  }

  function renderPager(pages) {
    var el = $("lab-pager");
    if (!el) return;
    if (pages <= 1) { el.innerHTML = ""; return; }
    el.innerHTML =
      '<button type="button" class="lab-btn lab-btn-sm" id="lab-prev"' + (page <= 1 ? " disabled" : "") + ">‹ " + esc(T.prev) + "</button>" +
      '<span class="lab-page-ind">' + page + " / " + pages + "</span>" +
      '<button type="button" class="lab-btn lab-btn-sm" id="lab-next"' + (page >= pages ? " disabled" : "") + ">" + esc(T.next) + " ›</button>";
    var pv = $("lab-prev"), nx = $("lab-next");
    if (pv) pv.addEventListener("click", function () { if (page > 1) { page--; renderPage(); scrollTop(); } });
    if (nx) nx.addEventListener("click", function () { page++; renderPage(); scrollTop(); });
  }

  function scrollTop() {
    var b = $("lab-results");
    if (b && b.scrollIntoView) b.scrollIntoView({ block: "start" });
  }

  function loadList() {
    var box = $("lab-results");
    if (!box) return;
    if (!hasApi()) { box.innerHTML = '<p class="lab-muted">' + esc(T.no_api) + "</p>"; return; }
    box.innerHTML = '<p class="lab-muted">' + esc(T.loading) + "</p>";
    fetch(apiq("action=list&limit=200")).then(function (r) { return r.json(); }).then(function (d) {
      if (d.ok) { ALL = d.items || []; applyFilter(); }
      else box.innerHTML = '<p class="lab-muted">' + esc(d.err || T.err_network) + "</p>";
    }).catch(function () { box.innerHTML = '<p class="lab-muted">' + esc(T.err_network) + "</p>"; });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var rf = $("lab-refresh");
    if (rf) rf.addEventListener("click", loadList);
    // 即時篩選/排序/分頁:從快取運算,不再每次打 GAS(瀏覽專用,上傳/下載在 APP 內)
    var fm = $("lab-f-motor"), fc = $("lab-f-country"), fcp = $("lab-f-completed"),
        fmd = $("lab-f-mode"), fps = $("lab-f-pagesize"), fsort = $("lab-f-sort");
    if (fm) fm.addEventListener("change", applyFilter);   // 下拉用 change
    if (fc) fc.addEventListener("input", applyFilter);    // 文字框用 input
    if (fcp) fcp.addEventListener("change", applyFilter);
    if (fmd) fmd.addEventListener("change", applyFilter); // 模式篩選
    if (fps) fps.addEventListener("change", applyFilter); // 顯示筆數
    if (fsort) fsort.addEventListener("change", applyFilter); // 排序下拉
    loadList();
  });
})();
"""


def build_lab_page(lab_cfg, lang, src_html, i18n):
    """產生 /lab/ 全球磨合資料平台頁(互動式 app,沿用 .guide-page 殼)。"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    s = lab_cfg["i18n"][lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/lab/"
    home_url = f"{SITE}{lang_prefix}/"

    # 1. <html lang>
    soup.html["lang"] = cfg["html_lang"]

    # 2. 砍現有 JSON-LD 與 hreflang
    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    # 3. 留 footer(含 D10 商標聲明)
    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    # 4. <title> / meta / canonical
    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    kw = s["keywords"]
    if lang != "en" and "en" in lab_cfg["i18n"]:
        kw = kw + ", " + lab_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    # 5. hreflang 三向 + x-default
    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": f"{SITE}{hl_prefix}/lab/"
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/lab/"
    }))

    # 6. JSON-LD: WebApplication + BreadcrumbList
    webapp_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": s["h1_for_ld"],
        "description": s["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Web",
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": s["breadcrumb"], "item": page_url},
        ],
    }
    for data in (webapp_ld, breadcrumb_ld):
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    # 7. <body>:guide-nav + app 主體 + footer
    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")

    # 7a. Hero
    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span></nav>'
    )
    hero_html = (
        f'<section class="lab-hero"><div class="container">{bc_html}'
        f'<div class="lab-eyebrow">{s["eyebrow"]}</div>'
        f'<h1 class="lab-hero-title">{s["hero_title"]}</h1>'
        f'<p class="lab-hero-p">{s["hero_p"]}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(hero_html, "html.parser"))

    # 7b. APP 導引區(上傳/下載皆於 MotorLab APP 內進行,網頁僅瀏覽)
    up_html = (
        f'<section class="lab-section"><div class="container">'
        f'<div class="lab-eyebrow">{s["up_eyebrow"]}</div>'
        f'<h2 class="lab-h2">{s["up_h2"]}</h2>'
        f'<div class="lab-appnote">'
        f'<p class="lab-appnote-main">{s["app_cta"]}</p>'
        f'<p class="lab-tos">{s["tos"]}</p>'
        f'</div>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(up_html, "html.parser"))

    # 7c. 篩選 + 列表
    list_html = (
        f'<section class="lab-section lab-band"><div class="container">'
        f'<div class="lab-eyebrow">{s["ls_eyebrow"]}</div>'
        f'<h2 class="lab-h2">{s["ls_h2"]}</h2>'
        f'<p class="lab-lead">{s["ls_note"]}</p>'
        f'<div class="lab-filters">'
        f'<select id="lab-f-motor" class="lab-input">'
        f'<option value="">{s["f_motor"]}</option>'
        + "".join(f'<option value="{m}">{m}</option>' for m in LAB_MOTOR_MODELS) +
        f'</select>'
        f'<input type="text" id="lab-f-country" class="lab-input" placeholder="{s["f_country"]}">'
        f'<select id="lab-f-completed" class="lab-input">'
        f'<option value="">{s["f_comp_all"]}</option>'
        f'<option value="true">{s["f_comp_yes"]}</option>'
        f'<option value="false">{s["f_comp_no"]}</option>'
        f'</select>'
        f'<select id="lab-f-mode" class="lab-input">'
        f'<option value="">{s["f_mode_all"]}</option>'
        f'<option value="voltage">{s["f_mode_v"]}</option>'
        f'<option value="speed">{s["f_mode_s"]}</option>'
        f'</select>'
        f'<select id="lab-f-sort" class="lab-input" aria-label="{s["f_sort"]}">'
        f'<option value="">{s["f_sort"]}</option>'
        f'<option value="rpm_max_overall|-1">{s["c_rpm"]} ▼</option>'
        f'<option value="rpm_max_overall|1">{s["c_rpm"]} ▲</option>'
        f'<option value="rpm_avg_overall|-1">{s["c_rpm_avg"]} ▼</option>'
        f'<option value="rpm_avg_overall|1">{s["c_rpm_avg"]} ▲</option>'
        f'<option value="stable_current_overall|-1">{s["c_current"]} ▼</option>'
        f'<option value="stable_current_overall|1">{s["c_current"]} ▲</option>'
        f'</select>'
        f'<select id="lab-f-pagesize" class="lab-input" aria-label="{s["f_show"]}">'
        f'<option value="10">{s["f_show"]} 10</option>'
        f'<option value="50">{s["f_show"]} 50</option>'
        f'<option value="100">{s["f_show"]} 100</option>'
        f'</select>'
        f'<button type="button" class="lab-btn" id="lab-refresh">{s["f_refresh"]}</button>'
        f'<div class="lab-count" id="lab-count"></div>'
        f'</div>'
        f'<div class="lab-results" id="lab-results"><p class="lab-muted">{s["ls_loading"]}</p></div>'
        f'<div class="lab-pager" id="lab-pager"></div>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(list_html, "html.parser"))

    soup.body.append(main_el)
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    # 8. 內嵌 app script(注入 API URL 與該語言的 JS 字串)
    app_js = LAB_APP_JS.replace("__API_URL__", lab_cfg["api_url"])
    app_js = app_js.replace("__I18N_JSON__", json.dumps(s["js"], ensure_ascii=False))
    script_tag = soup.new_tag("script")
    script_tag.string = app_js
    soup.body.append(script_tag)

    return str(soup)


# ============================================================
# VERIFY:正版查驗頁(/verify/)
#   使用者在機器「系統設定 → 正版查驗」看到設備 ID(12 hex),來此輸入查驗。
#   靜態站無後端 → 用 JSONP 打 GAS verify_public,回兩態 {ok:true/false}(防探測)。
#   來源交接:firmware docs/website_verify_page_spec.md。目前用「方案 A」現成 URL,
#   之後改「方案 B」獨立唯讀 GAS 只需換 VERIFY["api_url"] 一行。
# ============================================================
VERIFY = {
    # 方案 B(spec §5):獨立唯讀 GAS(gas/verify_public_standalone.gs),內建 JSONP,
    # 只讀白名單、不曝光更新/白名單那支。已實測 JSONP 正常(2026-07-10)。
    "api_url": "https://script.google.com/macros/s/AKfycbyyxHYnwbg3r3KINjsTjllB1CCoKF6cc_F7uX34QVdfbB1Vw9JXtHD-bckOfjv7QspbSg/exec",
    "i18n": {
        "zh": {
            "title": "正版查驗 | MotorLab",
            "description": "輸入 MotorLab 馬達磨合機上的設備 ID,即時查驗是否為正版註冊機。",
            "keywords": "MotorLab 正版查驗, 設備 ID 查驗, 正版認證, 馬達磨合機正版",
            "breadcrumb": "正版查驗",
            "h1_for_ld": "MotorLab 正版查驗",
            "eyebrow": "Verify · 正版查驗",
            "hero_title": "正版查驗",
            "hero_p": "輸入機器「系統設定 → 正版查驗」顯示的設備 ID,即時查驗是否為正版註冊機。",
            "form_label": "設備 ID",
            "input_ph": "輸入設備 ID(12 碼)",
            "btn": "查驗",
            "note": "請確認你正在<b>官方網站</b>(https://motorlab-tw.github.io/)進行查驗。設備 ID 可在機器「系統設定 → 正版查驗」中查看。查驗結果僅代表該設備 ID 是否在正版名單,不涉及個人資料。",
            "js": {
                "checking": "查驗中…",
                "timeout": "✗ 連線逾時,請稍後再試",
                "netfail": "✗ 連線失敗,請稍後再試",
                "badfmt": "⚠ 設備 ID 需為 12 位十六進位(0-9, A-F)",
                "genuine": "✅ <b>正版認證</b>",
                "notfound": "❌ <b>查無此機</b>　此設備 ID 未在正版名單,請聯繫原購買通路。",
                "busy": "⏳ 查驗繁忙,請稍後再試"
            }
        },
        "en": {
            "title": "Genuine Product Verification | MotorLab",
            "description": "Enter the Device ID from your MotorLab motor break-in machine to instantly verify it is a genuine, registered unit.",
            "keywords": "MotorLab genuine verification, device ID check, product authenticity, genuine motor break-in machine",
            "breadcrumb": "Verify",
            "h1_for_ld": "MotorLab Genuine Product Verification",
            "eyebrow": "Verify",
            "hero_title": "Genuine Product Verification",
            "hero_p": "Enter the Device ID shown in your machine's System Settings → Genuine Verification to instantly check whether it is a genuine, registered unit.",
            "form_label": "Device ID",
            "input_ph": "Enter Device ID (12 chars)",
            "btn": "Verify",
            "note": "Please confirm you are on the <b>official website</b> (https://motorlab-tw.github.io/). Find your Device ID in the machine's System Settings → Genuine Verification. The result only indicates whether the Device ID is on the genuine list; no personal data is involved.",
            "js": {
                "checking": "Verifying…",
                "timeout": "✗ Connection timed out, please try again later",
                "netfail": "✗ Connection failed, please try again later",
                "badfmt": "⚠ Device ID must be 12 hex characters (0-9, A-F)",
                "genuine": "✅ <b>Genuine product verified</b>",
                "notfound": "❌ <b>Not found.</b>　This Device ID is not on the genuine list; please contact your place of purchase.",
                "busy": "⏳ Busy, please try again later"
            }
        },
        "ja": {
            "title": "正規品認証 | MotorLab",
            "description": "MotorLab モーター慣らし機の「デバイス ID」を入力し、正規登録機かどうかをその場で確認できます。",
            "keywords": "MotorLab 正規品認証, デバイス ID 確認, 正規品チェック, モーター慣らし機 正規品",
            "breadcrumb": "正規品認証",
            "h1_for_ld": "MotorLab 正規品認証",
            "eyebrow": "Verify · 正規品認証",
            "hero_title": "正規品認証",
            "hero_p": "機器の「システム設定 → 正規品認証」に表示されるデバイス ID を入力すると、正規登録機かどうかをその場で確認できます。",
            "form_label": "デバイス ID",
            "input_ph": "デバイス ID を入力(12 桁)",
            "btn": "確認",
            "note": "<b>公式サイト</b>(https://motorlab-tw.github.io/)で確認していることをご確認ください。デバイス ID は機器の「システム設定 → 正規品認証」で確認できます。結果はデバイス ID が正規リストにあるかどうかのみを示し、個人情報は関与しません。",
            "js": {
                "checking": "確認中…",
                "timeout": "✗ 接続タイムアウト、後でもう一度お試しください",
                "netfail": "✗ 接続に失敗しました、後でもう一度お試しください",
                "badfmt": "⚠ デバイス ID は 12 桁の十六進数(0-9, A-F)です",
                "genuine": "✅ <b>正規品として認証されました</b>",
                "notfound": "❌ <b>見つかりません。</b>　このデバイス ID は正規リストにありません。ご購入元にお問い合わせください。",
                "busy": "⏳ 混雑しています、後でもう一度お試しください"
            }
        }
    }
}

# /verify/ JSONP 查驗邏輯(__API_URL__ / __I18N_JSON__ 由 build_verify_page 取代)
VERIFY_APP_JS = r"""
(function(){
  var VERIFY_URL = "__API_URL__";
  var I18N = __I18N_JSON__;
  var input = document.getElementById('vf-id');
  var btn = document.getElementById('vf-btn');
  var out = document.getElementById('vf-result');
  function normMac(s){ return (s||'').toUpperCase().replace(/[^0-9A-F]/g,''); }
  function setResult(html, cls){ out.className = 'vf-result vf-show' + (cls ? (' ' + cls) : ''); out.innerHTML = html; }
  function verify(){
    var mac = normMac(input.value);
    if(!/^[0-9A-F]{12}$/.test(mac)){ setResult(I18N.badfmt, 'warn'); return; }
    setResult(I18N.checking, 'muted');
    btn.disabled = true;
    var cb = 'v_' + Date.now();
    var s = document.createElement('script');
    var timer = setTimeout(function(){ cleanup(); setResult(I18N.timeout, 'bad'); }, 12000);
    function cleanup(){ clearTimeout(timer); try{ delete window[cb]; }catch(e){ window[cb] = undefined; } if(s.parentNode) s.parentNode.removeChild(s); btn.disabled = false; }
    window[cb] = function(res){ cleanup(); render(res); };
    s.onerror = function(){ cleanup(); setResult(I18N.netfail, 'bad'); };
    s.src = VERIFY_URL + '?action=verify_public&mac=' + encodeURIComponent(mac) + '&callback=' + cb + '&t=' + Date.now();
    document.body.appendChild(s);
  }
  function render(res){
    if(res && res.reason === 'rate_limited'){ setResult(I18N.busy, 'warn'); return; }
    if(res && res.ok === true) setResult(I18N.genuine, 'ok');
    else setResult(I18N.notfound, 'bad');
  }
  if(btn) btn.addEventListener('click', verify);
  if(input){
    input.addEventListener('keydown', function(e){ if(e.key === 'Enter'){ e.preventDefault(); verify(); } });
    input.addEventListener('input', function(){ var p = input.selectionStart; input.value = normMac(input.value); try{ input.setSelectionRange(p, p); }catch(e){} });
  }
})();
"""

# 查驗頁專屬 CSS(注入 head;版面沿用 .lab-* 系統,只補表單與結果狀態)
VERIFY_CSS = """
.vf-box{max-width:520px;margin:0 auto;text-align:center}
.vf-label{display:block;font-size:13px;color:var(--text-muted);margin-bottom:8px;letter-spacing:.04em;text-transform:uppercase}
.vf-row{display:flex;gap:10px;flex-wrap:wrap;justify-content:center}
.vf-row .lab-input{flex:1;min-width:200px;font-family:monospace;font-size:18px;letter-spacing:.12em;text-align:center;text-transform:uppercase}
.vf-row .lab-btn{white-space:nowrap}
.vf-result{margin-top:22px;min-height:1.6em;font-size:17px;line-height:1.6;opacity:0;transition:opacity .18s}
.vf-result.vf-show{opacity:1}
.vf-result.ok{color:#34d399}
.vf-result.bad{color:var(--text-secondary)}
.vf-result.warn{color:#fbbf24}
.vf-result.muted{color:var(--text-muted)}
.vf-note{max-width:560px;margin:28px auto 0;font-size:13px;line-height:1.8;color:var(--text-muted)}
"""


def build_verify_page(verify_cfg, lang, src_html, i18n):
    """產生 /verify/ 正版查驗頁(靜態殼 + JSONP 查驗,沿用 .guide-page / .lab-* 殼)。"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    s = verify_cfg["i18n"][lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/verify/"
    home_url = f"{SITE}{lang_prefix}/"

    soup.html["lang"] = cfg["html_lang"]

    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    kw = s["keywords"]
    if lang != "en" and "en" in verify_cfg["i18n"]:
        kw = kw + ", " + verify_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    # 工具頁不進搜尋索引:本頁是給既有機主輸入設備 ID 的查驗工具,無搜尋需求
    # 且內容單薄(Google 實際回報「已檢索 — 目前尚未建立索引」)。用 noindex,
    # follow 明確表態(頁面照常可用、連結權重照走),並同步自 sitemap 移除。
    set_meta("name", "robots", "noindex, follow")
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": f"{SITE}{hl_prefix}/verify/"
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/verify/"
    }))

    # 查驗頁專屬 CSS
    style_tag = soup.new_tag("style")
    style_tag.string = VERIFY_CSS
    head.append(style_tag)

    webapp_ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": s["h1_for_ld"],
        "description": s["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "applicationCategory": "UtilitiesApplication",
        "operatingSystem": "Web",
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": s["breadcrumb"], "item": page_url},
        ],
    }
    for data in (webapp_ld, breadcrumb_ld):
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")

    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span></nav>'
    )
    hero_html = (
        f'<section class="lab-hero"><div class="container">{bc_html}'
        f'<div class="lab-eyebrow">{s["eyebrow"]}</div>'
        f'<h1 class="lab-hero-title">{s["hero_title"]}</h1>'
        f'<p class="lab-hero-p">{s["hero_p"]}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(hero_html, "html.parser"))

    form_html = (
        f'<section class="lab-section"><div class="container">'
        f'<div class="vf-box">'
        f'<label class="vf-label" for="vf-id">{s["form_label"]}</label>'
        f'<div class="vf-row">'
        f'<input type="text" id="vf-id" class="lab-input" maxlength="12" '
        f'autocapitalize="characters" autocomplete="off" spellcheck="false" '
        f'inputmode="latin" placeholder="{s["input_ph"]}">'
        f'<button type="button" class="lab-btn" id="vf-btn">{s["btn"]}</button>'
        f'</div>'
        f'<div class="vf-result" id="vf-result" aria-live="polite"></div>'
        f'<p class="vf-note">{s["note"]}</p>'
        f'</div>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(form_html, "html.parser"))

    soup.body.append(main_el)
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    app_js = VERIFY_APP_JS.replace("__API_URL__", verify_cfg["api_url"])
    app_js = app_js.replace("__I18N_JSON__", json.dumps(s["js"], ensure_ascii=False))
    script_tag = soup.new_tag("script")
    script_tag.string = app_js
    soup.body.append(script_tag)

    return str(soup)


# ============================================================
# PRESALE:搶先登記・意向調查頁(/presale/)
#   即將開賣(限量首批・預計 2027 上半年;原訂 2026 年底,開發延後)。首頁 hero 只放吸引連結 → 本頁填意向 →
#   送出後回首頁。靜態站無後端 → JSONP 打 GAS(gas/waitlist_standalone.gs)。
#   欄位:email(必填)+ 購買意願 + 版本 + 期望價格(自由填含幣別)+ 所在國家
#   (時區/語系離線偵測、Intl.DisplayNames 在地化、可改)。
# ============================================================
PRESALE = {
    # 部署 gas/waitlist_standalone.gs 後,把 /exec 網址填到這行:
    "api_url": "https://script.google.com/macros/s/AKfycbxnF-wU3tgnxN4TBrlpgzuuaiL87GuhEwwbiqXtrMjwIhmzoHy9Ddv15_j_vuELck07/exec",
    "i18n": {
        "zh": {
            "title": "意向調查・限量首批 | MotorLab 馬達磨合機",
            "description": "MotorLab 精密馬達磨合/檢測機預計 2027 上半年限量首批發售。留下 email 與購買意向,開賣第一時間通知你,也協助我們把首批數量備得剛剛好。",
            "keywords": "MotorLab 預購, 馬達磨合機 預購, 限量首批, 意向調查, mini 四驅車 馬達磨合機",
            "breadcrumb": "意向調查",
            "h1_for_ld": "MotorLab 意向調查・限量首批",
            "eyebrow": "Pre-launch · 意向調查",
            "hero_title": "意向調查・限量首批",
            "badge": "2027 上半年限量首批・意向調查",
            "hero_p": "MotorLab 精密馬達磨合/檢測機預計 <b>2027 上半年</b>限量首批發售。留個資料、告訴我你的購買意向。<br>原訂 2026 年底發售,因開發時程延後而調整;開賣時間確定後,會第一時間通知已登記的朋友。",
            "photos_title": "首批開發測試版・實機實拍",
            "photos_note": "此為首批開發測試版實機,已可通電運作;非最終量產版本,最終外觀與規格以量產版為準。",
            "photos_alt": ["MotorLab 馬達磨合機開發測試版實機外觀", "MotorLab 馬達磨合機通電運作,藍色電源指示燈亮起", "MotorLab 開發測試版實機多台實拍"],
            "video_title": "實機測試・馬達運轉即時數據",
            "video_cap": "開發測試版實機操作片段",
            "video_alt": "MotorLab 開發測試版實機運轉馬達,Web 介面即時顯示電流與轉速",
            "email_label": "Email(必填)",
            "email_ph": "you@example.com",
            "intent_label": "購買意願",
            "intent_opts": ["開賣就想買", "看價格再決定", "先了解、觀望"],
            "edition_label": "想要的版本",
            "edition_opts": ["PRO(完整・含 AI 健康管理)", "M1(入門)", "還沒決定"],
            "qty_label": "購買數量",
            "qty_ph": "例:1 台 / 2–3 台",
            "price_label": "期望價格(選填)",
            "price_ph": "例:NT$3500 / ¥15000 / US$120",
            "country_label": "所在國家/地區",
            "country_ph": "你的國家/地區",
            "select_ph": "請選擇",
            "btn": "送出意向",
            "note": "這些資料僅用於開賣通知與首批數量規劃,不濫發信、不轉給第三方。",
            "done_title": "感謝您的填寫",
            "done_sub": "已收到你的購買意向,正在返回首頁…",
            "js": {
                "lang": "zh",
                "bademail": "⚠ 請輸入正確的 email",
                "sending": "送出中…",
                "ok": "✓ 感謝!已收到你的意向,開賣第一時間通知你。正在返回首頁…",
                "err": "✗ 送出失敗,請稍後再試,或私訊 IG @motorlab.tw。",
                "soon": "登記管道即將開放 —— 先追蹤 IG @motorlab.tw"
            }
        },
        "en": {
            "title": "Interest Survey · Limited First Batch | MotorLab",
            "description": "MotorLab's precision motor break-in / test machine ships in a limited first batch in the first half of 2027. Leave your email and buying intent and we will notify you the moment it launches.",
            "keywords": "MotorLab pre-order, motor break-in machine pre-order, limited first batch, intent survey, mini 4wd motor break-in machine",
            "breadcrumb": "Interest Survey",
            "h1_for_ld": "MotorLab Interest Survey · Limited First Batch",
            "eyebrow": "Pre-launch · Interest survey",
            "hero_title": "Interest Survey · Limited First Batch",
            "badge": "H1 2027 · Limited first batch · Interest survey",
            "hero_p": "MotorLab's precision motor break-in / test machine ships in a limited first batch in the <b>first half of 2027</b>. Leave your details and tell us your buying intent.<br>The launch was originally planned for late 2026 and has moved because development is taking longer; everyone who has signed up will be notified first once the date is set.",
            "photos_title": "First-batch dev / test units · real photos",
            "photos_note": "These are first-batch development / test units, shown powered on — not the final production version. Final appearance and specs follow the production release.",
            "photos_alt": ["MotorLab motor break-in machine, first-batch development / test unit", "MotorLab motor break-in machine powered on, blue indicator LED lit", "MotorLab first-batch development / test units"],
            "video_title": "Live motor test · real-time telemetry",
            "video_cap": "Dev / test unit · operation clip",
            "video_alt": "MotorLab dev / test unit running a motor, web UI showing live current and RPM",
            "email_label": "Email (required)",
            "email_ph": "you@example.com",
            "intent_label": "Buying intent",
            "intent_opts": ["Ready to buy at launch", "Depends on the price", "Just exploring for now"],
            "edition_label": "Which edition",
            "edition_opts": ["PRO (full · with AI health management)", "M1 (entry)", "Not sure yet"],
            "qty_label": "Quantity",
            "qty_ph": "e.g. 1 / 2–3 units",
            "price_label": "Target price (optional)",
            "price_ph": "e.g. US$120 / NT$3500 / ¥15000",
            "country_label": "Country / region",
            "country_ph": "Your country / region",
            "select_ph": "Select…",
            "btn": "Submit intent",
            "note": "Used only to notify you at launch and plan the first batch. No spam, never shared with third parties.",
            "done_title": "Thank you!",
            "done_sub": "Your buying intent is recorded. Returning to home…",
            "js": {
                "lang": "en",
                "bademail": "⚠ Please enter a valid email",
                "sending": "Sending…",
                "ok": "✓ Thank you! Your intent is in — we’ll notify you at launch. Returning to home…",
                "err": "✗ Submission failed, please try again later, or DM IG @motorlab.tw.",
                "soon": "Sign-ups opening soon — follow IG @motorlab.tw"
            }
        },
        "ja": {
            "title": "意向調査・限定初回ロット | MotorLab",
            "description": "MotorLab 精密モーター慣らし/検査機は 2027 年上半期に限定初回ロットで発売予定。メールと購入意向をご登録いただくと、発売時に一番にお知らせします。",
            "keywords": "MotorLab 予約, モーター慣らし機 予約, 限定初回ロット, 意向調査, ミニ四駆 モーター慣らし機",
            "breadcrumb": "意向調査",
            "h1_for_ld": "MotorLab 意向調査・限定初回ロット",
            "eyebrow": "Pre-launch · 意向調査",
            "hero_title": "意向調査・限定初回ロット",
            "badge": "2027 年上半期限定初回ロット・意向調査",
            "hero_p": "MotorLab 精密モーター慣らし/検査機は <b>2027 年上半期</b>に限定初回ロットで発売予定です。ご連絡先と購入意向をお知らせください。<br>当初は 2026 年末の発売を予定していましたが、開発スケジュールの遅れにより変更しました。発売時期が確定しましたら、ご登録いただいた方へ最初にお知らせします。",
            "photos_title": "初回ロット開発・テスト版・実機写真",
            "photos_note": "初回ロットの開発・テスト版実機です(通電動作中)。最終量産版ではなく、最終的な外観・仕様は量産版に準じます。",
            "photos_alt": ["MotorLab モーター慣らし機 開発・テスト版の実機", "MotorLab モーター慣らし機 通電動作、青色の電源LED点灯", "MotorLab 初回ロット開発・テスト版の実機(複数台)"],
            "video_title": "実機テスト・モーター回転のリアルタイム計測",
            "video_cap": "開発・テスト版実機の操作クリップ",
            "video_alt": "MotorLab 開発・テスト版実機がモーターを回転、Web UI が電流と回転数をリアルタイム表示",
            "email_label": "メール(必須)",
            "email_ph": "you@example.com",
            "intent_label": "購入意向",
            "intent_opts": ["発売したら買いたい", "価格次第", "まずは検討中"],
            "edition_label": "希望バージョン",
            "edition_opts": ["PRO(フル・AI ヘルス管理付き)", "M1(エントリー)", "まだ未定"],
            "qty_label": "購入台数",
            "qty_ph": "例:1 台 / 2–3 台",
            "price_label": "希望価格(任意)",
            "price_ph": "例:¥15000 / US$120 / NT$3500",
            "country_label": "国 / 地域",
            "country_ph": "あなたの国 / 地域",
            "select_ph": "選択してください",
            "btn": "意向を送信",
            "note": "発売のお知らせと初回ロットの数量計画にのみ使用します。スパムや第三者提供はありません。",
            "done_title": "ご記入ありがとうございます",
            "done_sub": "購入意向を受け付けました。ホームへ戻ります…",
            "js": {
                "lang": "ja",
                "bademail": "⚠ 正しいメールアドレスを入力してください",
                "sending": "送信中…",
                "ok": "✓ ありがとうございます!意向を受け付けました。発売時にお知らせします。ホームへ戻ります…",
                "err": "✗ 送信に失敗しました。後でもう一度、または IG @motorlab.tw へ。",
                "soon": "登録は近日開始 — IG @motorlab.tw をフォロー"
            }
        }
    }
}

# /presale/ JSONP 送出邏輯(__API_URL__ / __HOME_URL__ / __LOCALE__ / __I18N_JSON__ 由 build_presale_page 取代)
PRESALE_APP_JS = r"""
(function () {
  var API = "__API_URL__";
  var HOME = "__HOME_URL__";
  var LOCALE = "__LOCALE__";
  var I18N = __I18N_JSON__;
  function byId(id) { return document.getElementById(id); }
  var form = byId('ps-form'), email = byId('ps-email'), intent = byId('ps-intent'),
      edition = byId('ps-edition'), qty = byId('ps-qty'), price = byId('ps-price'),
      country = byId('ps-country'), btn = byId('ps-btn'), msg = byId('ps-msg');
  // 所在國家:時區→ISO 區碼(退回語系副標籤),用 Intl.DisplayNames 在地化成國名並預填(可改)
  var TZ = { 'Asia/Taipei':'TW','Asia/Tokyo':'JP','Asia/Kuala_Lumpur':'MY','Asia/Kuching':'MY','Asia/Hong_Kong':'HK','Asia/Singapore':'SG','Asia/Shanghai':'CN','Asia/Chongqing':'CN','Asia/Urumqi':'CN','Asia/Macau':'MO','Asia/Seoul':'KR','Asia/Bangkok':'TH','Asia/Jakarta':'ID','Asia/Manila':'PH','Asia/Ho_Chi_Minh':'VN','Asia/Kolkata':'IN','Asia/Dubai':'AE','Australia/Sydney':'AU','Australia/Melbourne':'AU','Australia/Perth':'AU','Pacific/Auckland':'NZ','Europe/London':'GB','Europe/Paris':'FR','Europe/Berlin':'DE','Europe/Madrid':'ES','Europe/Rome':'IT','Europe/Amsterdam':'NL','Europe/Warsaw':'PL','America/New_York':'US','America/Chicago':'US','America/Denver':'US','America/Los_Angeles':'US','America/Toronto':'CA','America/Vancouver':'CA','America/Sao_Paulo':'BR','America/Mexico_City':'MX' };
  var det = { region: '', tz: '', locale: '' };
  try { det.tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  det.locale = navigator.language || navigator.userLanguage || '';
  det.region = TZ[det.tz] || '';
  if (!det.region) { var m = det.locale.match(/[-_]([A-Za-z]{2})\b/); if (m) det.region = m[1].toUpperCase(); }
  function regionName(cc) { try { if (cc && typeof Intl !== 'undefined' && Intl.DisplayNames) { return (new Intl.DisplayNames([LOCALE], { type: 'region' })).of(cc) || ''; } } catch (e) {} return ''; }
  if (country && !country.value) { country.value = regionName(det.region); }
  function setMsg(t, cls) { msg.textContent = t; msg.className = 'ps-msg ps-show' + (cls ? (' ' + cls) : ''); }
  function submit(e) {
    if (e && e.preventDefault) e.preventDefault();
    var em = (email.value || '').trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em)) { setMsg(I18N.bademail, 'warn'); if (email.focus) email.focus(); return false; }
    if (API.indexOf('script.google') < 0) { setMsg(I18N.soon, 'muted'); return false; }
    btn.disabled = true; setMsg(I18N.sending, 'muted');
    var cb = 'ps_' + Date.now(); var s = document.createElement('script');
    var timer = setTimeout(function () { cleanup(); btn.disabled = false; setMsg(I18N.err, 'bad'); }, 12000);
    function cleanup() { clearTimeout(timer); try { delete window[cb]; } catch (x) { window[cb] = undefined; } if (s.parentNode) s.parentNode.removeChild(s); }
    window[cb] = function (r) {
      cleanup();
      if (r && r.ok) {
        if (form) form.style.display = 'none';
        var done = byId('ps-done'); if (done) done.style.display = 'block';
        setTimeout(function () { location.href = HOME; }, 2600);
      } else { btn.disabled = false; setMsg(I18N.err, 'bad'); }
    };
    s.onerror = function () { cleanup(); btn.disabled = false; setMsg(I18N.err, 'bad'); };
    var q = '?action=presale&email=' + encodeURIComponent(em)
      + '&intent=' + encodeURIComponent(intent ? intent.value : '')
      + '&edition=' + encodeURIComponent(edition ? edition.value : '')
      + '&qty=' + encodeURIComponent(qty ? qty.value.trim() : '')
      + '&price=' + encodeURIComponent(price ? price.value.trim() : '')
      + '&country=' + encodeURIComponent(country ? country.value.trim() : '')
      + '&region=' + encodeURIComponent(det.region)
      + '&tz=' + encodeURIComponent(det.tz)
      + '&locale=' + encodeURIComponent(det.locale)
      + '&lang=' + encodeURIComponent(I18N.lang || '')
      + '&callback=' + cb + '&t=' + Date.now();
    s.src = API + q; document.body.appendChild(s); return false;
  }
  if (form) form.addEventListener('submit', submit);
})();
"""

# 搶先登記頁專屬 CSS(注入 head;沿用 .guide-page / .lab-* 殼,補表單樣式)
PRESALE_CSS = """
.ps-box{max-width:560px;margin:0 auto}
.ps-form{display:flex;flex-direction:column;gap:16px}
.ps-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.ps-field{display:flex;flex-direction:column;gap:6px;text-align:left}
.ps-lab{font-size:13px;color:var(--text-muted);letter-spacing:.03em}
.ps-input{width:100%;box-sizing:border-box;padding:12px 14px;background:var(--bg-primary,#0f1216);border:1px solid var(--border,#2b313c);border-radius:10px;color:var(--text-primary,#e8ebf0);font-size:15px;font-family:inherit}
.ps-input:focus{outline:none;border-color:#35d0df}
.ps-btn{width:100%;margin-top:2px}
.ps-msg{min-height:1.4em;font-size:15px;line-height:1.6;opacity:0;transition:opacity .18s;text-align:center}
.ps-msg.ps-show{opacity:1}
.ps-msg.ok{color:#34d399}
.ps-msg.bad{color:#f87171}
.ps-msg.warn{color:#fbbf24}
.ps-msg.muted{color:var(--text-muted)}
.ps-note{font-size:12.5px;line-height:1.7;color:var(--text-muted);text-align:center;margin:0}
.ps-badge{display:inline-block;margin:4px 0 2px;padding:7px 14px;border-radius:999px;background:rgba(53,208,223,.10);border:1px solid rgba(53,208,223,.35);color:#8fe3ee;font-size:13.5px;font-weight:600;letter-spacing:.02em}
.ps-done{text-align:center;padding:48px 12px}
.ps-done-t{font-size:clamp(26px,5vw,40px);font-weight:700;color:var(--text-primary,#e8ebf0);line-height:1.35;margin-bottom:14px}
.ps-done-s{font-size:16px;line-height:1.7;color:var(--text-muted)}
.ps-photos-sec{padding-top:6px}
.ps-photos-t{text-align:center;font-size:clamp(17px,3vw,22px);font-weight:700;color:var(--text-primary,#e8ebf0);margin:0 0 18px}
.ps-photos{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;max-width:1000px;margin:0 auto}
.ps-photo{margin:0;border:1px solid var(--border,#2b313c);border-radius:12px;overflow:hidden;background:var(--bg-primary,#0f1216)}
.ps-photo img{width:100%;height:auto;display:block;aspect-ratio:4/3;object-fit:cover}
.ps-photos-note{margin-top:14px}
.ps-video-sec{padding-bottom:8px}
.ps-video-wrap{max-width:900px;margin:0 auto;border:1px solid var(--border,#2b313c);border-radius:12px;overflow:hidden;background:#000}
.ps-video{width:100%;height:auto;display:block;aspect-ratio:16/9}
@media(max-width:520px){.ps-grid{grid-template-columns:1fr}}
@media(max-width:640px){.ps-photos{grid-template-columns:1fr;max-width:420px}}
"""


def build_presale_page(presale_cfg, lang, src_html, i18n):
    """產生 /presale/ 搶先登記・意向調查頁(靜態殼 + JSONP 送出 → 成功後回首頁)。"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    s = presale_cfg["i18n"][lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/presale/"
    home_url = f"{SITE}{lang_prefix}/"

    soup.html["lang"] = cfg["html_lang"]

    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    kw = s["keywords"]
    if lang != "en" and "en" in presale_cfg["i18n"]:
        kw = kw + ", " + presale_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": f"{SITE}{hl_prefix}/presale/"
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/presale/"
    }))

    style_tag = soup.new_tag("style")
    style_tag.string = PRESALE_CSS
    head.append(style_tag)

    webpage_ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": s["h1_for_ld"],
        "description": s["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": s["breadcrumb"], "item": page_url},
        ],
    }
    for data in (webpage_ld, breadcrumb_ld):
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")

    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span></nav>'
    )
    hero_html = (
        f'<section class="lab-hero"><div class="container">{bc_html}'
        f'<div class="lab-eyebrow">{s["eyebrow"]}</div>'
        f'<h1 class="lab-hero-title">{s["hero_title"]}</h1>'
        f'<div class="ps-badge">{s["badge"]}</div>'
        f'<p class="lab-hero-p">{s["hero_p"]}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(hero_html, "html.parser"))

    # 實機測試 demo 影片(最強佐證:機器實際運轉馬達 + Web UI 即時數據)
    video_html = (
        f'<section class="lab-section ps-video-sec"><div class="container">'
        f'<h2 class="ps-photos-t">{html.escape(s["video_title"])}</h2>'
        f'<div class="ps-video-wrap">'
        f'<video class="ps-video" controls playsinline preload="none" '
        f'controlslist="nodownload noremoteplayback" disablepictureinpicture '
        f'oncontextmenu="return false" '
        f'poster="/images/motorlab-motor-test-demo-poster.jpg" '
        f'aria-label="{html.escape(s["video_alt"])}" width="1280" height="720">'
        f'<source src="/images/motorlab-motor-test-demo.mp4" type="video/mp4">'
        f'</video></div>'
        f'<p class="ps-note ps-photos-note">{html.escape(s["video_cap"])}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(video_html, "html.parser"))

    # 首批開發測試版・實機實拍(信任佐證;放在 hero 與表單之間)
    ps_photos = ["motorlab-first-batch-unit.jpg",
                 "motorlab-first-batch-powered.jpg",
                 "motorlab-first-batch-units.jpg"]
    ps_alts = s["photos_alt"]
    figs = "".join(
        f'<figure class="ps-photo"><img src="/images/{fn}" '
        f'alt="{html.escape(ps_alts[i])}" loading="lazy" width="1200" height="900"></figure>'
        for i, fn in enumerate(ps_photos)
    )
    photos_html = (
        f'<section class="lab-section ps-photos-sec"><div class="container">'
        f'<h2 class="ps-photos-t">{html.escape(s["photos_title"])}</h2>'
        f'<div class="ps-photos">{figs}</div>'
        f'<p class="ps-note ps-photos-note">{html.escape(s["photos_note"])}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(photos_html, "html.parser"))

    def opts(items):
        o = f'<option value="" selected>{html.escape(s["select_ph"])}</option>'
        for it in items:
            o += f'<option value="{html.escape(it)}">{html.escape(it)}</option>'
        return o

    form_html = (
        f'<section class="lab-section"><div class="container"><div class="ps-box">'
        f'<form id="ps-form" class="ps-form">'
        f'<label class="ps-field"><span class="ps-lab">{s["email_label"]}</span>'
        f'<input type="email" id="ps-email" class="ps-input" required autocomplete="email" '
        f'placeholder="{s["email_ph"]}"></label>'
        f'<div class="ps-grid">'
        f'<label class="ps-field"><span class="ps-lab">{s["intent_label"]}</span>'
        f'<select id="ps-intent" class="ps-input">{opts(s["intent_opts"])}</select></label>'
        f'<label class="ps-field"><span class="ps-lab">{s["edition_label"]}</span>'
        f'<select id="ps-edition" class="ps-input">{opts(s["edition_opts"])}</select></label>'
        f'<label class="ps-field"><span class="ps-lab">{s["qty_label"]}</span>'
        f'<input type="text" id="ps-qty" class="ps-input" maxlength="20" '
        f'inputmode="numeric" placeholder="{s["qty_ph"]}"></label>'
        f'<label class="ps-field"><span class="ps-lab">{s["price_label"]}</span>'
        f'<input type="text" id="ps-price" class="ps-input" maxlength="40" '
        f'placeholder="{s["price_ph"]}"></label>'
        f'<label class="ps-field"><span class="ps-lab">{s["country_label"]}</span>'
        f'<input type="text" id="ps-country" class="ps-input" maxlength="60" '
        f'autocomplete="country-name" placeholder="{s["country_ph"]}"></label>'
        f'</div>'
        f'<button type="submit" class="lab-btn ps-btn" id="ps-btn">{s["btn"]}</button>'
        f'<div class="ps-msg" id="ps-msg" aria-live="polite"></div>'
        f'<p class="ps-note">{s["note"]}</p>'
        f'</form>'
        f'<div id="ps-done" class="ps-done" style="display:none" aria-live="polite">'
        f'<div class="ps-done-t">{s["done_title"]}</div>'
        f'<div class="ps-done-s">{s["done_sub"]}</div>'
        f'</div>'
        f'</div></div></section>'
    )
    main_el.append(BeautifulSoup(form_html, "html.parser"))

    soup.body.append(main_el)
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    app_js = PRESALE_APP_JS.replace("__API_URL__", presale_cfg["api_url"])
    app_js = app_js.replace("__HOME_URL__", home_url)
    app_js = app_js.replace("__LOCALE__", cfg["html_lang"])
    app_js = app_js.replace("__I18N_JSON__", json.dumps(s["js"], ensure_ascii=False))
    script_tag = soup.new_tag("script")
    script_tag.string = app_js
    soup.body.append(script_tag)

    return str(soup)


# ============================================================
# MANUAL:使用者手冊(/docs/user-manual/,D23 docs 分類首篇)
#   內容來自韌體 repo USER_MANUAL.md,守 D6(無硬體型號)。
#   sections 由本機工具 _manual_md2sections.py 從韌體 repo 三語 Markdown 轉出(工單 #25 圖解版),勿手改;
#   來源改版時重跑該工具。
#   每語言 = meta(title/desc/...) + sections[{id,t,html}]。
#   build_manual_page() 產生「左側目錄 + 右側章節」的長文件頁,沿用 .guide-page 殼。
# ============================================================
MANUAL = {
    "slug": "user-manual",
    "type": "docs",
    "fw": "v3.13.0",
    "i18n": {
        "zh": {
            "title": "MotorLab 使用者手冊:馬達磨合機操作說明 | MotorLab",
            "description": "MotorLab Mini 4WD® 馬達磨合機完整使用手冊 — 連線、馬達特性量測、磨合兩種模式、AI 智慧磨合、馬達測試、歷史紀錄、全球磨合資料庫、AI 健康管理、軸承/電刷測試、田宮馬達規格、系統設定、安全保護、WiFi 重設與常見問題。對應韌體 v3.13.0。",
            "keywords": "MotorLab 使用手冊, 馬達磨合機操作, 馬達磨合機說明書, MotorLab 教學, 馬達磨合機設定",
            "breadcrumb": "使用者手冊",
            "eyebrow": "Docs · 使用者手冊",
            "h1": "MotorLab 使用者手冊",
            "lead": "Mini 4WD® 馬達磨合機完整操作說明。對應韌體 v3.13.0。功能隨版本更新,新版可能多出未列選項。圖中畫面可能與你機器上的版本略有不同，操作方式大致相同。圖中的馬達型號、數值與紀錄內容為示意，請以你機器上的設定為準。",
            "toc_label": "目錄",
            "fw_note": "本手冊適用 MotorLab v3.13.0 韌體(2026-12-25)。",
        },
        "en": {
            "title": "MotorLab User Manual: Motor Break-in Machine Guide | MotorLab",
            "description": "Complete user manual for the MotorLab Mini 4WD® motor break-in machine — connection, motor characterization, two-mode break-in, AI smart break-in, testing, history records, global database, AI health management, bearing/brush tests, Tamiya motor specs, system settings, safety, WiFi reset and FAQ. For firmware v3.13.0.",
            "keywords": "MotorLab user manual, motor break-in machine guide, MotorLab instructions, motor tester manual, Mini 4WD break-in machine",
            "breadcrumb": "User Manual",
            "eyebrow": "Docs · User Manual",
            "h1": "MotorLab User Manual",
            "lead": "Complete operating guide for the Mini 4WD® motor break-in machine. For firmware v3.13.0. Features evolve with each release; newer firmware may add options not listed here. Screens may look slightly different from the version on your machine; operation is largely the same. The motor models, values, and record contents shown in the figures are examples only; refer to the settings on your own machine.",
            "toc_label": "Contents",
            "fw_note": "This manual applies to MotorLab firmware v3.13.0 (2026-12-25).",
        },
        "ja": {
            "title": "MotorLab ユーザーマニュアル:モーター慣らし機操作ガイド | MotorLab",
            "description": "MotorLab Mini 4WD® モーター慣らし機の完全ユーザーマニュアル — 接続、モーター特性測定、慣らし 2 モード、AI スマート慣らし、テスト、履歴記録、グローバルデータ庫、AI 健康管理、ベアリング/ブラシ測定、タミヤモーター規格、システム設定、安全保護、WiFi リセット、FAQ。ファームウェア v3.13.0 対応。",
            "keywords": "MotorLab マニュアル, モーター慣らし機 操作, MotorLab 使い方, モーターテスター 説明書, ミニ四駆 慣らし機",
            "breadcrumb": "ユーザーマニュアル",
            "eyebrow": "Docs · ユーザーマニュアル",
            "h1": "MotorLab ユーザーマニュアル",
            "lead": "Mini 4WD® モーター慣らし機の完全操作ガイド。ファームウェア v3.13.0 対応。機能はバージョンごとに更新され、新版では未記載の項目が増える場合があります。お使いのバージョンによって画面の見た目が一部異なる場合がありますが、操作方法はほぼ同じです。図中のモーター型番、数値、記録内容は一例です。実際の内容は、お使いの本機の設定を基準としてください。",
            "toc_label": "目次",
            "fw_note": "本マニュアルは MotorLab ファームウェア v3.13.0（2026-12-25）に対応します。",
        },
    },
    "sections": {
        "zh": [
            {"id": "precautions", "t": "〇、使用前必讀・安全須知", "html": (
                "<div class='manual-note'><b>首次使用前請詳閱本章。未依安全須知使用所造成之人身傷害、財物損失或機器損害，使用者須自負責任，亦不予保固。</b></div><h3>電源安全</h3><ul><li>本機須用 <b>DC 5 V／6 A 以上</b>、<b>具安規認證</b>的電源供應器。</li><li><b>使用規格不符的電源（電壓過高、劣質、無安規、來路不明或改裝）將導致機器損壞，並有引發火災的危險；因此造成的故障或損害不予保固。</b></li><li>勿在電源線材或接頭破損、發燙、有異味時繼續使用。</li></ul><h3>運轉安全（馬達高速旋轉）</h3><ul><li><b>馬達運轉中，嚴禁用手、工具或任何物體觸碰轉軸、齒輪或反射盤</b>——高速旋轉會造成割傷、捲入、飛甩傷害。</li><li>運轉前確認馬達<b>牢固裝在治具上</b>，未固定的馬達高速旋轉可能飛脫。</li><li><b>臉部、頭髮、鬆散衣物、飾品</b>勿靠近運轉中的馬達。</li><li>馬達與周邊零件運轉後會<b>發熱燙手</b>，停機後勿立即徒手觸摸。</li><li>運轉中若有異音、異味、冒煙、火花，<b>立即切斷電源</b>並檢查。</li></ul><h3>環境安全</h3><ul><li><b>本機不防水</b>：使用與存放<b>遠離水源、潮濕、雨淋</b>；勿讓液體（水、油、飲料）潑濺到機身或電路。</li><li>放置於<b>平穩、堅固、耐熱、不可燃</b>的桌面；勿在鋪毯、紙張、易燃物上運作。</li><li>保持四周<b>通風散熱</b>，勿覆蓋機身散熱孔；勿在密閉高溫環境長時間運作。</li><li>遠離火源、熱源、陽光直曬。</li></ul><h3>操作安全</h3><ul><li><b>兒童請在成人監護下使用</b>；零件與馬達含小物與尖銳邊緣，勿讓幼童單獨接觸。</li><li>勿自行拆解、改裝機器或電路；勿以本機驅動非指定的馬達或負載。</li><li><b>端子僅供連接馬達</b>，勿接電池、電源或其他負載，以免短路損壞。</li><li>長時間不使用時<b>拔除電源</b>。</li></ul><h3>量測重複性（同一台機器、同一顆馬達、跨場次）</h3><table class='manual-table'><thead><tr><th>項目</th><th>重複性</th></tr></thead><tbody><tr><td>磁力類</td><td>±5%</td></tr><tr><td>內耗類</td><td>±3%</td></tr><tr><td>轉速</td><td>±1%</td></tr><tr><td>扭力預測</td><td>±10%</td></tr><tr><td>軸承完全靜止時間</td><td>±10%（約 ±0.2 秒）</td></tr><tr><td>電刷落點圖</td><td>不設絕對規格</td></tr></tbody></table><div class='manual-note'><b>變化沒超過上表範圍，就先當量測散布。</b></div><h3>量測數據注意</h3><ul><li>本機數據<b>僅供同一台機器上的前後對照與相對比較</b>；不同設備的數據有系統性差異，<b>勿與他人或市售數據直接比較</b>。</li><li>量測時請勿使用<b>導電型磨合油</b>（會使讀數失真，見「五、馬達磨合」）。</li><li><b>溫度會影響量測數據，各量測數據僅供參考。</b> 各結果頁都標示當次的「量測溫度」；跨日或跨季比較同一顆馬達時請一併看溫度，溫差越大，數字的可比性越低。</li></ul><div class='manual-note'>本機內建多重自動防護（見「十七、安全與保護」），但這些是輔助，<b>不能取代使用者的安全操作與看管</b>。</div>"
            )},
            {"id": "start", "t": "一、快速開始", "html": (
                "<div class='manual-note'><b>接電源前務必確認</b>：本機須用 <b>DC 5 V／6 A 以上</b>、具安規認證的電源供應器。<b>使用規格不符的電源會導致機器損壞、甚至引發火災，且不予保固</b>（見「〇、使用前必讀」與「十七、安全與保護」）。</div><h3>接上電源與馬達</h3><figure><img src='/images/manual-art-01-setup.png' alt='接線示意' width='1640' height='680' loading='lazy'></figure><ol><li>電源供應器 — 接上機器，指示燈亮並聽到開機嗶聲</li><li>機器 — 放在平穩、耐熱的桌面</li><li>馬達 — 牢固裝在治具上</li><li>手機、平板或電腦 — 用來操作機器</li></ol><h3>連線並完成兩項首次設定</h3><ol><li>把裝置的 WiFi 連到「MotorTester」（預設密碼 <code>12345678</code>）</li><li>用瀏覽器開啟 <code>http://10.10.10.1/</code>（見「二、連線」）</li><li>進「系統設定」的「WiFi 設定」，把密碼改成強密碼，否則任何人都能連上操作機器（見「十六、系統設定」）</li><li>進「系統設定」的「模組校正」，<b>先把馬達拆下</b>再執行一次，全自動約 3 分鐘（見「十六、系統設定」）</li></ol>"
            )},
            {"id": "connect", "t": "二、連線", "html": (
                "<div class='manual-note'>用手機、平板或電腦的瀏覽器操作機器，不需要安裝任何程式。</div><h3>連上機器</h3><figure><img src='/images/manual-art-02-connect.png' alt='連線示意' width='1640' height='520' loading='lazy'></figure><ol><li>手機、平板或電腦 — 打開 WiFi 設定</li><li>機器的 WiFi 熱點 — 選「MotorTester」並輸入密碼</li><li>機器 — 熱點沒有對外網路，裝置提示「無網際網路」時選擇保持連線</li><li>瀏覽器的網址列 — 輸入 <code>http://10.10.10.1/</code>（開頭是 http，不是 https）</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>內容</th></tr></thead><tbody><tr><td>網址</td><td><code>http://10.10.10.1/</code></td></tr><tr><td>熱點預設名稱／密碼</td><td><code>MotorTester</code>／<code>12345678</code></td></tr><tr><td>裝置</td><td>手機、平板、筆電皆可</td></tr><tr><td>連線數</td><td>同時只有一台可操作</td></tr></tbody></table><h3>加捷徑（不必每次打網址）</h3><p>先連上機器的 WiFi 並開啟操作介面，再依裝置加入捷徑；之後點圖示即可進入。</p><figure><img src='/images/manual-art-02-shortcut-phone.png' alt='手機與平板加捷徑' width='1640' height='500' loading='lazy'></figure><ol><li>瀏覽器的選單 — 點開（iPhone／iPad 是 Safari 的分享鍵，Android 是瀏覽器選單）</li><li>選單裡的項目 — 選「加入主畫面」（Android 為「新增至主畫面」）</li><li>主畫面上的圖示 — 之後點它直接進入</li></ol><figure><img src='/images/manual-art-02-shortcut-pc.png' alt='電腦加捷徑' width='1640' height='480' loading='lazy'></figure><ol><li>瀏覽器的選單 — 點開</li><li>選單裡的項目 — 選「建立捷徑」或「安裝為應用程式」</li><li>桌面上的圖示 — 之後點它直接進入</li></ol><p>電腦也可以把網址列的網址拖到桌面。網址請存成 <code>http://10.10.10.1/</code>。</p><h3>單一連線（多台切換）</h3><figure><img src='/images/manual-art-02-single.png' alt='單一連線示意' width='1640' height='560' loading='lazy'></figure><ol><li>先連上的裝置 — 顯示「已被其他裝置接管，請重新整理本頁以重新連線」，畫面停止更新</li><li>後連上的裝置 — 自動成為操作端</li><li>機器 — 進行中的磨合或測試不受換裝置影響</li></ol><p>要換回原來的裝置，在該裝置上重新整理頁面即可。</p>"
            )},
            {"id": "home", "t": "三、首頁", "html": (
                "<div class='manual-note'>所有功能的入口。標題顯示 <code>MotorLab M1</code> 或 <code>MotorLab PRO</code>。</div><figure><img src='/images/manual-03-home_c.png' alt='首頁' width='1640' height='1052' loading='lazy'></figure><ol><li>標題 — 看目前的版本（M1 或 PRO）</li><li>「馬達特性量測」— 量出馬達的特性參數與損耗（見四）</li><li>「馬達磨合程式」— 照自己的配方磨合（見五）</li><li>「馬達測試程式」— 單階段即時觀察（見九）</li><li>「歷史紀錄」— 查看、套用、匯出磨合紀錄（見十）</li><li>「AI 智慧馬達健康管理」— 追蹤每顆馬達的狀態變化，Pro（見十二）</li><li>「AI 扭力預測系統」— 與官方標準比較扭力，Pro（見八）</li><li>「AI 智慧磨合(beta)」— 一鍵全自動磨合，Pro（見六）</li><li>「軸承阻力測試」— 量軸承順暢度（見十三）</li><li>「電刷接觸穩定測試」— 看電刷接觸穩不穩（見十四）</li><li>「全球磨合資料庫」— 瀏覽與下載其他玩家的紀錄（見十一）</li><li>「田宮馬達規格」— 官方規格速查（見十五）</li><li>「系統設定」— 機器的各項設定（見十六）</li><li>連線狀態 — 顯示「已連線」才可操作</li></ol><h3>運轉中的首頁</h3><figure><img src='/images/manual-03-home-running_c.png' alt='運轉中的首頁' width='1640' height='1002' loading='lazy'></figure><ol><li>正在執行的功能 — 只有這一個按鈕可按</li><li>其他功能 — 變灰，等目前的程序結束</li></ol><p><b>注意</b></p><ul><li>M1 版的三個 Pro 功能按鈕為灰色，點下會提示升級。</li></ul>"
            )},
            {"id": "charexp", "t": "四、馬達特性量測", "html": (
                "<div class='manual-note'>全自動量出馬達的特性參數與損耗，供同型號馬達互相比較。過程溫和，適合全新未磨合馬達。<br><b>量測誤差：±5%</b></div><h3>開始量測</h3><figure><img src='/images/manual-04-mchar_c.png' alt='馬達特性量測' width='1640' height='982' loading='lazy'></figure><ol><li>方向 — 選正轉或反轉（預設正轉）</li><li>「馬達型號」— 選這顆馬達的型號</li><li>「備註」— 填識別用的文字（選填）</li><li>「開始量測」— 按下後全程自動</li><li>「量測紀錄」— 查看以前量過的結果</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>方向</td><td>正轉／反轉</td><td>正轉</td></tr><tr><td>馬達型號</td><td>田宮 15 款＋Other</td><td>Hyper-Dash PRO</td></tr><tr><td>備註</td><td>40 字以內</td><td>空白</td></tr></tbody></table><h3>量測中</h3><figure><img src='/images/manual-04-mchar-progress_c.png' alt='量測中' width='1640' height='792' loading='lazy'></figure><ol><li>狀態 — 顯示「數據收集中」；分段之間顯示「準備下一段…」</li><li>進度條 — 全程約 6～7 分鐘</li><li>「中止」— 提前結束量測</li></ol><h3>看結果</h3><figure><img src='/images/manual-04-mchar-result_c.png' alt='量測結果' width='1640' height='1066' loading='lazy'></figure><ol><li>選別重點 — 同型號馬達互比，先看 I0</li><li>結果表 — 每一項都標了方向（越高越好、越低越好、僅參考、資料品質）</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>怎麼看</th></tr></thead><tbody><tr><td>I0（無載電流）</td><td>同轉速下越低越好</td></tr><tr><td>Km（品質因數）</td><td>越高越好</td></tr><tr><td>T_loss（損耗轉矩）</td><td>越低越好</td></tr><tr><td>起轉電壓</td><td>僅參考</td></tr><tr><td>損耗擬合 R²</td><td>越接近 1 越可信</td></tr><tr><td>3 趟一致性 (I0)</td><td>純數值，自行判讀</td></tr><tr><td>量測溫度</td><td>供核對</td></tr></tbody></table><h3>量測紀錄</h3><figure><img src='/images/manual-04-mrec_c.png' alt='量測紀錄' width='1640' height='1546' loading='lazy'></figure><ol><li>筆數 — 最多 50 筆，滿了自動刪最舊</li><li>一筆紀錄 — 每次成功量測自動儲存</li><li>「檢視」— 看這筆的完整結果</li><li>「刪除」— 移除這筆紀錄</li></ol><figure><img src='/images/manual-04-mrec-detail_c.png' alt='量測紀錄詳情' width='1640' height='948' loading='lazy'></figure><ol><li>紀錄名稱 — 型號加備註</li><li>結果表 — 內容與量測完成時相同</li></ol><p><b>注意</b></p><ul><li>量測中請勿觸碰馬達；進度條一開始就會前進，分段之間短暫停轉屬正常。</li><li>磨合後再量同一顆做對照最有參考價值；損耗類請在相近溫度下比較。</li><li>全新未磨合的馬達，3 趟一致性的數值天生偏大，磨合完成後再量會收斂。</li><li>馬達剛裝上或冷機後第一次量測可能偏高，以第二次起為準。</li><li>量測失敗會顯示「量測失敗 (馬達未起轉 / 鎖定逾時 / 過流), 請重試」；反覆失敗請檢查轉速感測器與反射盤的對位。</li></ul>"
            )},
            {"id": "breakin", "t": "五、馬達磨合（兩種模式）", "html": (
                "<div class='manual-note'>低速長時間運轉，讓電刷與整流子貼合到最佳接觸。</div><div class='manual-note'><b>磨合前請勿在軸承上油。</b> 油沾到電刷或整流子會使量測失準，也會大幅拉長磨合時間；磨合完成後再上油。（AI 智慧磨合同樣適用）</div><table class='manual-table'><thead><tr><th>模式</th><th>適合</th><th>一句話</th></tr></thead><tbody><tr><td>電壓模式</td><td>有自己配方的玩家</td><td>各階段固定電壓運轉</td></tr><tr><td>轉速模式 (Beta)</td><td>想以轉速為基準的玩家</td><td>各階段自動控速在設定的轉速</td></tr></tbody></table><p>想一鍵全自動的玩家，請用「AI 智慧磨合(beta)」（Pro，見六）。</p><h3>認識磨合頁</h3><figure><img src='/images/manual-05-breakin_c.png' alt='馬達磨合頁' width='1640' height='2506' loading='lazy'></figure><ol><li>狀態列 — 看目前是待機、執行中或冷卻中</li><li>即時數據 — 看電流、電壓、轉速、KV、溫度與「本階段運轉」秒數</li><li>模式 — 選「電壓模式」或「轉速模式 (Beta)」（運轉中不可切換）</li><li>「馬達型號」— 選這顆馬達的型號</li><li>「備註」— 填識別用的文字（選填）</li><li>「判停標準」— 選「純時間限制」或「智慧穩定」</li><li>「磨合趟數」— 選 1～6 趟</li><li>階段表 — 設定每個階段的參數</li><li>「啟動」— 開始磨合</li><li>「暫停運轉」— 暫停後變成「恢復運轉」</li><li>「停止」— 結束這次磨合</li><li>「歸零」— 待機時清除上一次的顯示</li><li>「回首頁」— 回首頁，磨合在背景繼續（冷卻中與暫停中不可按）</li></ol><h3>設定階段表（電壓模式）</h3><figure><img src='/images/manual-05-breakin-table_c.png' alt='階段表' width='1640' height='810' loading='lazy'></figure><ol><li>「磨合趟數」— 選要跑幾趟</li><li>預估總時長 — 看整套要跑多久</li><li>「電壓V」— 填這個階段的電壓，0 為跳過</li><li>「方向」— 選正轉或反轉</li><li>「磨合秒」— 填這個階段運轉的秒數</li><li>「冷卻秒」— 填階段結束後的冷卻秒數</li><li>「暫停」— 選 ON 則這個階段之後停住等你</li><li>「穩定容差±mA」— 填判定穩定的容許範圍</li><li>「穩定值mA」— 看這個階段的結果</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>判停標準</td><td>純時間限制／智慧穩定</td><td></td></tr><tr><td>磨合趟數</td><td>1～6</td><td>1</td></tr><tr><td>電壓V</td><td>0（跳過）、0.6～4.0</td><td></td></tr><tr><td>方向</td><td>正／反</td><td></td></tr><tr><td>磨合秒</td><td>10～600</td><td>10</td></tr><tr><td>冷卻秒</td><td>10～600</td><td>10</td></tr><tr><td>暫停</td><td>ON／OFF</td><td>OFF</td></tr><tr><td>穩定容差±mA</td><td>2～50</td><td>50</td></tr></tbody></table><p>輸入值超出範圍會自動改為上下限並閃一次提示；改完自動套用。</p><h3>多趟磨合</h3><figure><img src='/images/manual-05-breakin-passes_c.png' alt='多趟磨合' width='1640' height='1034' loading='lazy'></figure><ol><li>「磨合趟數」— 選 2 以上</li><li>分頁籤 — 切換要編輯的那一趟</li><li>「本趟複製到之後所有趟」— 把這一趟的參數複製到後面各趟</li></ol><h3>轉速模式 (Beta)</h3><figure><img src='/images/manual-05-breakin-speed_c.png' alt='轉速模式' width='1640' height='1332' loading='lazy'></figure><ol><li>「轉速模式 (Beta)」— 切到轉速模式</li><li>「判停標準」— 選「嚴格」「標準」或「寬鬆」</li><li>「轉速rpm」— 填這個階段的目標轉速，0 為跳過</li><li>「穩定電壓V」— 看這個階段的結果；推不到目標轉速時顯示「未達標」</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th></tr></thead><tbody><tr><td>轉速rpm</td><td>0（跳過）、6000～30000，每 1000 一階</td></tr><tr><td>判停標準</td><td>嚴格（磨得較透、較久）／標準／寬鬆（較快換階）</td></tr></tbody></table><p>方向、時間、趟數、複製的操作與電壓模式相同。</p><h3>運轉中</h3><figure><img src='/images/manual-05-breakin-running_c.png' alt='運轉中' width='1640' height='2450' loading='lazy'></figure><ol><li>狀態列 — 顯示「執行中」與目前的階段</li><li>「目前階段」— 看跑到第幾趟、哪個階段</li><li>「本階段運轉」— 看本階段已運轉幾秒、共幾秒</li><li>圖表 — 看電流與轉速的走勢</li><li>階段表 — 運轉中鎖定，不能修改</li><li>「暫停運轉」— 緩停後暫停</li><li>「停止」— 緩停後結束，紀錄標為使用者中止</li></ol><h3>階段之間的冷卻</h3><figure><img src='/images/manual-05-breakin-cooling_c.png' alt='冷卻中' width='1640' height='2444' loading='lazy'></figure><ol><li>狀態列 — 顯示「冷卻中」</li><li>「目前階段」— 看是哪個階段的冷卻</li><li>「停止」— 可在冷卻中結束磨合</li><li>「回首頁」— 冷卻中變灰不可按，進入下一階段後恢復</li><li>「暫停運轉」— 冷卻中仍可按</li></ol><h3>暫停與恢復</h3><figure><img src='/images/manual-05-breakin-paused_c.png' alt='暫停中' width='1640' height='2444' loading='lazy'></figure><ol><li>狀態列 — 顯示「暫停中」</li><li>「恢復運轉」— 從斷點接續；暫停期間只有這個按鈕可按</li></ol><h3>階段暫停（階段表的「暫停」欄）</h3><figure><img src='/images/manual-05-breakin-hold_c.png' alt='階段暫停' width='1640' height='2524' loading='lazy'></figure><ol><li>提示 — 機器嗶一長聲後停住，並顯示「已依設定在第 x 趟階段 c 之後暫停，按「恢復運轉」繼續下一階段」</li><li>「恢復運轉」— 檢查完馬達後按下，接著跑下一階段</li></ol><h3>範例：新馬達的「逐趟縮容差」磨合</h3><p>「判停標準」選「智慧穩定」，穩定容差由寬到窄、一趟縮一格。</p><table class='manual-table'><thead><tr><th>趟</th><th>穩定容差±mA</th><th>磨合秒（當上限用）</th></tr></thead><tbody><tr><td>1</td><td>50</td><td>60</td></tr><tr><td>2</td><td>30</td><td>90</td></tr><tr><td>3</td><td>20</td><td>120</td></tr><tr><td>4</td><td>10</td><td>180</td></tr><tr><td>5</td><td>5</td><td>240</td></tr></tbody></table><table class='manual-table'><thead><tr><th>你看到的</th><th>下一步</th></tr></thead><tbody><tr><td>階段提早換階</td><td>下一趟縮一格</td></tr><tr><td>階段幾乎都跑滿時間</td><td>下一趟用同一個容差再跑一次</td></tr><tr><td>縮到最小容差仍大多提早換階</td><td>磨合完成</td></tr><tr><td>同一個容差連續兩趟都跑滿時間</td><td>到此為止，不要再縮</td></tr></tbody></table><div class='manual-note'>每顆馬達能達到的穩定程度天生不同；縮不下去時再磨沒有幫助，反而增加磨耗。</div><p>冷卻秒維持 60 以上，讓馬達在趟與趟之間確實降溫。</p><p><b>注意</b></p><ul><li>每階段的順序：緩啟動 → 運轉中 → 緩停止 → 冷卻中 → 下一階段；全部完成嗶 3 聲並自動存入「歷史紀錄」。</li><li>運轉中與暫停中所有設定鎖定。</li><li>暫停沒有時間限制；恢復後階段已跑的秒數保留。</li><li>階段暫停的設定與實際等待秒數會寫進該次歷史紀錄；套用配方時一併套回。</li><li>轉速模式每個階段開始到計時之間有一段爬升時間，目標轉速越高越久，屬正常。</li><li>階段暫停的最後一個階段設 ON 沒有作用；要結束請先恢復再按「停止」。</li><li>磨合途中請勿斷電：斷電視同中止，暫停進度與本場資料都不保留。</li><li>高溫會自動停止並存檔。</li><li>「本階段運轉」只累計全速運轉的秒數。</li></ul><div class='manual-note'><b>請勿使用「導電潤滑油」。</b> 含導電碳粉的磨合油會讓轉速瞬間上升、電壓瞬間下降，那是碳粉暫時導電的假象，不是馬達磨好了；讀數會失真偏樂觀。已使用者請徹底洗淨後再上機量測。一般的軸承微量潤滑不受影響。</div>"
            )},
            {"id": "smartbreakin", "t": "六、AI 智慧磨合(beta)（Pro）", "html": (
                "<div class='manual-note'>一鍵全自動磨合：一場磨到這顆的最佳狀態、自動停止。</div><h3>啟動</h3><figure><img src='/images/manual-06-ab_c.png' alt='AI 智慧磨合' width='1640' height='1876' loading='lazy'></figure><ol><li>「馬達型號」— 選這顆馬達的型號</li><li>「底盤」— 選實車的底盤，正反轉才與實車一致</li><li>「時間上限」— 選「磨到完成為止」、2h、3h 或 4h</li><li>「啟動」— 按下後全自動</li><li>「停止」— 想中途結束時按下</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>馬達型號</td><td>15 款（其中碳刷類 7 款可啟動，見下方注意）</td><td></td></tr><tr><td>底盤</td><td>依型號軸型列出</td><td></td></tr><tr><td>時間上限</td><td>磨到完成為止／2h／3h／4h</td><td>3h</td></tr></tbody></table><h3>磨合中</h3><figure><img src='/images/manual-06-ab-running_c.png' alt='磨合中' width='1640' height='2012' loading='lazy'></figure><ol><li>即時資訊 — 看「目前輪次」「目前動作」「電流變動」「累計迴轉數」</li><li>「電流趨勢」— 每一輪一個點</li><li>「停止」— 立即停止，已完成的數據保留在畫面上</li></ol><h3>完成</h3><figure><img src='/images/manual-06-ab-done_c.png' alt='完成' width='1640' height='2330' loading='lazy'></figure><ol><li>結果訊息 — 看這一場怎麼結束</li><li>磨前後對照 — 看「停止方式」「磨合前電流穩定度」「磨合後電流穩定度」</li><li>「電流趨勢」— 看整場的走勢</li></ol><table class='manual-table'><thead><tr><th>結果訊息</th><th>意思</th></tr></thead><tbody><tr><td>磨合完成 — 這顆馬達已磨順, 可以上場</td><td>正常完成</td></tr><tr><td>時間上限已到, 尚未確認完成 — 再啟動會從頭重跑一場</td><td>到時間上限</td></tr><tr><td>已手動停止</td><td>按了「停止」</td></tr><tr><td>已達安全上限, 自動停止</td><td>自動保護</td></tr><tr><td>異常停止</td><td>見「十七、安全與保護」</td></tr></tbody></table><p><b>注意</b></p><ul><li>目前僅支援碳刷類 7 款（Hyper-Dash PRO／Mach-Dash PRO／Hyper-Dash 3／Sprint-Dash／Power-Dash／Ultra-Dash／Plasma-Dash）；其餘 8 款會顯示「此型號暫不支援智慧磨合」，請改用「馬達磨合程式」。</li><li>型號與底盤軸型不符時「啟動」變灰，並顯示「底盤與馬達軸型不符，請重新選擇底盤」。</li><li>「底盤」與「系統設定」的「馬達與底盤」是同一個設定。</li><li>多數馬達約 1.5～2 小時。</li><li>過程中馬達正反轉交替、轉速時快時慢、中途短暫停轉都屬正常，請勿拔電。</li><li>新馬達前段的點位先往上是正常的。</li><li>曲線與數據只顯示本場；按「歸零」或啟動新場即清除。</li><li>正常完成後會提示到「AI 智慧馬達健康管理」建立健康指紋。</li></ul>"
            )},
            {"id": "standardflow", "t": "七、標準磨合流程（磨前量測 → 磨合 → 磨後量測）", "html": (
                "<div class='manual-note'>想知道磨合有沒有效，照這個流程走。</div><figure><img src='/images/manual-art-07-flow_c.png' alt='標準磨合流程' width='1640' height='500' loading='lazy'></figure><h3>路線 A — 用「AI 智慧磨合(beta)」（Pro）</h3><ol><li>「AI 智慧磨合(beta)」— 啟動後磨到自動停</li><li>完成畫面 — 看結果訊息與磨前後對照（見六）</li><li>建立健康指紋 — 到「AI 智慧馬達健康管理」新增馬達（見十二）</li></ol><h3>路線 B — M1 版，或自己設參數磨合</h3><ol start='4'><li>「馬達特性量測」— 磨合前先量一次</li><li>「馬達磨合程式」— 照自己的配方磨合</li><li>「馬達特性量測」— 磨合後再量一次</li><li>「量測紀錄」— 打開兩筆對照</li><li>建立健康指紋 — Pro 版建議在磨合完成後建立（見十二）</li></ol><table class='manual-table'><thead><tr><th>看什麼</th><th>有效的樣子</th></tr></thead><tbody><tr><td>起轉電壓</td><td>下降</td></tr><tr><td>Km（品質因數）</td><td>上升</td></tr><tr><td>I0（無載電流）、T_loss（損耗轉矩）</td><td>升降都可能，不能單獨判讀</td></tr></tbody></table><p><b>注意</b></p><ul><li>磨合剛結束建議稍等數分鐘再做磨後量測。</li><li>磨合後別用「AI 扭力預測系統」判斷磨合效果：磨合後預測最大扭力通常會下降，這是正常的，不代表馬達變弱。</li><li>乾淨的新馬達磨合後空轉電流常常上升，髒污或久置的馬達則可能下降，兩種都正常。</li></ul>"
            )},
            {"id": "torque", "t": "八、AI 扭力預測系統（Pro）", "html": (
                "<div class='manual-note'>以田宮官方規格為基準推算這顆馬達的扭力，和官方標準畫在同一張圖上。<br><b>量測誤差：±10%</b></div><h3>開始預測</h3><figure><img src='/images/manual-08-tp_c.png' alt='AI 扭力預測系統' width='1640' height='790' loading='lazy'></figure><ol><li>「馬達型號」— 選這顆馬達的型號，型號選錯結果就沒有意義</li><li>「備註」— 填識別用的文字（選填）</li><li>「開始預測」— 按下後全程自動，約 90 秒</li></ol><h3>預測中</h3><figure><img src='/images/manual-08-tp-progress_c.png' alt='預測中' width='1640' height='792' loading='lazy'></figure><ol><li>狀態 — 顯示「數據收集中」</li><li>進度條 — 看目前進度</li><li>「中止」— 提前結束</li></ol><h3>看結果</h3><figure><img src='/images/manual-08-tp-result_c.png' alt='扭力預測結果' width='1640' height='1774' loading='lazy'></figure><ol><li>「扭力預測圖」— 比較「田宮官方標準」與「本顆預測」兩條線的高低</li><li>數值 — 看「預測最大扭力」「平均轉速」「額定點扭力」「內部損耗」與量測溫度</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>怎麼看</th></tr></thead><tbody><tr><td>扭力預測圖</td><td>線在標準線下方＝力氣比標準小</td></tr><tr><td>預測最大扭力</td><td>數字越大力氣越大</td></tr><tr><td>平均轉速</td><td>供參考</td></tr><tr><td>額定點扭力</td><td>同型號互比用；括號內是標準值</td></tr><tr><td>內部損耗</td><td>越低越好</td></tr></tbody></table><p><b>注意</b></p><ul><li>量測未完成時，先檢查馬達架設與轉速感測對位，再重測。</li><li>這是參考值，不是扭力計實測；用途是比較不同馬達或同一顆的長期變化。</li><li>扭力是天生的，磨合改不了，別拿它判斷磨合效果。</li><li>同型號不同顆數值不同是正常的個體差異。</li><li>先做一次「馬達特性量測」（同型號、同備註），結果才會有「額定點扭力」與「內部損耗」。</li><li>過程中請勿觸碰馬達；高溫會自動中止。</li></ul>"
            )},
            {"id": "test", "t": "九、馬達測試", "html": (
                "<div class='manual-note'>單階段即時觀察，不寫入紀錄。<br><b>量測誤差：±1%（轉速）</b></div><h3>設定並啟動</h3><figure><img src='/images/manual-09-test_c.png' alt='馬達測試' width='1640' height='1320' loading='lazy'></figure><ol><li>「電壓V」— 填測試電壓</li><li>方向 — 選正轉或反轉</li><li>「時間」— 填運轉秒數</li><li>「穩定容差±」— 填判定穩定的容許範圍</li><li>判停標準 — 選「純時間限制」或「智慧穩定」</li><li>「啟動」— 開始測試</li><li>「停止」— 結束測試</li><li>「歸零」— 清除上一次的顯示</li><li>「回首頁」— 回首頁</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>電壓V</td><td>0.6～4.0</td><td>1.0</td></tr><tr><td>時間</td><td>10～600 秒</td><td>10</td></tr><tr><td>穩定容差±</td><td>2～50 mA</td><td>50</td></tr><tr><td>判停標準</td><td>純時間限制／智慧穩定</td><td>智慧穩定</td></tr></tbody></table><h3>測試中</h3><figure><img src='/images/manual-09-test-running_c.png' alt='測試中' width='1640' height='1368' loading='lazy'></figure><ol><li>狀態列 — 顯示「執行中」</li><li>即時數據 — 看電流、電壓、轉速、溫度</li><li>「KV」— 看目前轉速除以馬達電壓的值</li><li>圖表 — 看電流與轉速的走勢</li><li>「停止」— 提前結束</li></ol><p><b>注意</b></p><ul><li>此設定與磨合頁各自獨立。</li><li>反轉接正轉前先按一次「停止」。</li><li>電壓上限 4.0 V 是為了保護馬達，請勿設法繞過。</li><li>按下「啟動」立即開始。選「純時間限制」時跑滿設定時間；選「智慧穩定」時可能在時間到之前結束。</li></ul>"
            )},
            {"id": "records", "t": "十、歷史紀錄", "html": (
                "<div class='manual-note'>自動儲存每次磨合的完整資料，最多 50 筆。</div><h3>紀錄清單</h3><figure><img src='/images/manual-10-records_c.png' alt='歷史紀錄' width='1640' height='2746' loading='lazy'></figure><ol><li>筆數 — 看目前存了幾筆</li><li>「管理」— 設定容量滿時的做法、清除全部</li><li>「匯入紀錄」— 匯入之前匯出的檔案</li><li>一筆紀錄 — 顯示名稱、時間、時長、模式、結束原因與摘要</li><li>「檢視」— 看每個階段的數據</li><li>「套用」— 把這筆的配方套回磨合頁</li><li>「匯出」— 下載成檔案</li><li>「刪除」— 移除這筆（不可復原）</li></ol><h3>紀錄詳情</h3><figure><img src='/images/manual-10-records-detail_c.png' alt='紀錄詳情' width='1640' height='2366' loading='lazy'></figure><ol><li>紀錄名稱 — 看是哪一筆</li><li>「編輯名稱」— 改這筆的名稱</li><li>「摘要」— 看整場的結果</li><li>「階段詳情」— 看每趟每階段的數據</li><li>設定參數 — 看套用時會還原的值</li><li>「套用此設定到磨合頁」— 把配方套回磨合頁</li><li>「匯出此紀錄」— 下載成檔案</li><li>「刪除此紀錄」— 移除這筆</li><li>「分享到全球資料庫」— 上傳給其他玩家（見十一）</li></ol><h3>套用</h3><figure><img src='/images/manual-10-records-apply_c.png' alt='套用確認' width='1640' height='554' loading='lazy'></figure><ol><li>提示 — 磨合頁目前的設定會被覆蓋</li><li>確認 — 按下後套用並跳到磨合頁</li></ol><h3>匯出</h3><figure><img src='/images/manual-10-records-export_c.png' alt='匯出格式' width='1640' height='596' loading='lazy'></figure><ol><li>說明 — JSON 可重新匯入，CSV 可用試算表開啟</li><li>格式 — 選「CSV」或「JSON」</li></ol><h3>管理</h3><figure><img src='/images/manual-10-records-manage_c.png' alt='紀錄管理' width='1640' height='832' loading='lazy'></figure><ol><li>「目前儲存:」— 看筆數</li><li>「Flash 用量:」— 看儲存空間（運轉中不更新，停止後更新）</li><li>「達上限時自動覆蓋最舊紀錄」— 預設勾選，滿 50 筆自動刪最舊</li><li>「清除全部紀錄」— 刪除所有紀錄（不可復原）</li></ol><h3>匯入</h3><figure><img src='/images/manual-10-records-import_c.png' alt='匯入紀錄' width='1640' height='680' loading='lazy'></figure><ol><li>選擇檔案 — 選之前匯出的 JSON</li><li>「開始匯入」— 匯入這筆紀錄</li></ol><p><b>注意</b></p><ul><li>摘要的平均轉速與穩定電流是最後一個有值階段的數字；最高溫度是全場峰值。</li><li>「平均RPM」前的「≈」表示該階段轉速未達穩定標準。</li><li>匯入只收 JSON；同一筆重複匯入會覆蓋；被改過內容或非同批機器的檔會被拒絕。</li><li>匯出檔名為 <code>motorlab_&lt;日期&gt;_&lt;時間&gt;_&lt;型號&gt;[_&lt;備註&gt;]</code>。</li><li>取消勾選「達上限時自動覆蓋最舊紀錄」後，滿 50 筆時磨合無法啟動，須先清出空間。</li><li>軟體更新與 WiFi 重設都不會清除紀錄。</li></ul>"
            )},
            {"id": "database", "t": "十一、全球磨合資料庫", "html": (
                "<div class='manual-note'>與全球玩家分享磨合紀錄，機器直接連網完成。需連到有外網的 WiFi（M1、Pro 都能用）。</div><h3>瀏覽與下載</h3><figure><img src='/images/manual-11-share_c.png' alt='全球磨合資料庫' width='1640' height='1710' loading='lazy'></figure><ol><li>「馬達型號」— 依型號篩選</li><li>「國家」— 依國家篩選</li><li>「完成狀態」— 依是否完成篩選</li><li>模式 — 依磨合模式篩選</li><li>「排序」— 選排列順序</li><li>「顯示筆數」— 選每頁 10、50 或 100 筆</li><li>「重新整理 (連線取最新)」— 連網取得最新 100 筆</li><li>清單 — 看每筆的型號、分享者、國家、轉速、穩定值、日期</li><li>「下載」— 存進本機的「歷史紀錄」</li><li>「套用」— 存入並把配方套到磨合頁</li><li>換頁 — 按「上一頁」「下一頁」</li></ol><h3>分享自己的紀錄</h3><figure><img src='/images/manual-11-share-upload_c.png' alt='分享確認' width='1640' height='844' loading='lazy'></figure><ol><li>公開內容 — 確認將公開的欄位（型號、備註、分享者、國家、完整數據）</li><li>確認 — 按下後上傳</li></ol><p><b>注意</b></p><ul><li>分享從「歷史紀錄」的紀錄詳情按「分享到全球資料庫」開始。</li><li>上傳即同意公開；需移除請來信 <b>motorlab.tw@gmail.com</b>。</li><li>下載的紀錄會經過驗證。</li><li>連到沒有外網的 WiFi 會提示無法連到伺服器。</li></ul>"
            )},
            {"id": "health", "t": "十二、AI 智慧馬達健康管理（Pro）", "html": (
                "<div class='manual-note'>為每顆馬達建立健康指紋，之後定期重測，看從指紋以來的變化。跟自己比，不跟別顆比。<br><b>量測誤差：±5%</b></div><h3>馬達清單</h3><figure><img src='/images/manual-12-health_c.png' alt='馬達清單' width='1640' height='836' loading='lazy'></figure><ol><li>「+ 新增馬達」— 為一顆馬達建立健康指紋</li><li>馬達卡片 — 點卡片看詳情</li><li>「完整檢測」— 比對磁力、內耗、電刷接觸</li><li>「快速檢測」— 只比對內耗</li><li>「改名」— 改這顆馬達的名稱</li><li>「刪除」— 移除這顆馬達</li></ol><h3>新增馬達</h3><figure><img src='/images/manual-12-health-create_c.png' alt='新增馬達' width='1640' height='642' loading='lazy'></figure><ol><li>「馬達型號」— 選這顆馬達的型號（必選）</li><li>「備註」— 填識別用的文字（選填）</li><li>「建立指紋」— 按下後自動建立指紋，約 7～8 分鐘</li></ol><h3>檢測中</h3><figure><img src='/images/manual-12-health-progress_c.png' alt='檢測中' width='1640' height='580' loading='lazy'></figure><ol><li>狀態 — 顯示「數據收集中」</li><li>進度條 — 看目前進度</li><li>「強制中止」— 提前結束</li></ol><h3>檢測結果</h3><figure><img src='/images/manual-12-health-result_c.png' alt='檢測結果' width='1640' height='1470' loading='lazy'></figure><ol><li>比對對象 — 看這次是跟哪一次比</li><li>結果表 — 看各項的「上次」「這次」「變化」</li><li>「確定」— 關閉結果</li></ol><h3>馬達詳情</h3><figure><img src='/images/manual-12-health-detail_c.png' alt='馬達詳情' width='1640' height='1052' loading='lazy'></figure><ol><li>馬達名稱 — 看是哪一顆</li><li>「健康指紋」— 看建立指紋當時的數值</li><li>「從指紋以來的變化」— 看各項的「目前值」「對指紋」「量測誤差範圍」「落點」</li></ol><figure><img src='/images/manual-12-health-trend_c.png' alt='趨勢與歷次檢測' width='1640' height='2706' loading='lazy'></figure><ol><li>「量測變化趨勢」— 起點是建立指紋的那一次，各項以它為 100%</li><li>「怎麼讀這張圖」— 圖的判讀說明</li><li>「歷次檢測」— 看每一次檢測的數值</li></ol><table class='manual-table'><thead><tr><th>落點</th><th>意思</th></tr></thead><tbody><tr><td>帶內</td><td>在量測誤差範圍內，不代表馬達變了</td></tr><tr><td>帶外</td><td>超出量測誤差範圍</td></tr><tr><td>帶外 ↑損耗／帶外 ↓損耗</td><td>超出範圍，並標示損耗變大或變小</td></tr></tbody></table><p><b>注意</b></p><ul><li>先把馬達磨合完成再建立指紋；指紋代表這顆的最佳狀態。</li><li>出現「此馬達的指紋為舊版格式, 請重建指紋後再檢測。」時，依提示重建一次指紋。</li><li>系統只呈現數值與變化，不評分，也不判斷該不該更換。</li><li>連續兩次都落在帶外，才建議當作真的變化。</li><li>電流與轉速一起上升，才是接觸面隨磨耗增加的樣子；只有一個動不算。</li><li>洗馬達或深度保養之後請重建指紋。</li><li>每顆最多 50 次歷史，整機最多 20 顆。</li><li>檢測中勿斷電、勿按其他按鈕；高溫會自動中止。</li><li>內耗與電刷相關數值請盡量在相近溫度下比較。</li></ul>"
            )},
            {"id": "bearing", "t": "十三、軸承阻力測試", "html": (
                "<div class='manual-note'>量軸承順暢度，任何版本可用。完全靜止時間越久，軸承越順。<br><b>量測誤差：±10%</b></div><h3>開始測試</h3><figure><img src='/images/manual-13-bearing_c.png' alt='軸承阻力測試' width='1640' height='708' loading='lazy'></figure><ol><li>「測試電壓」— 選 2.4 V 或 3.0 V</li><li>「開始測試」— 按下後全程自動</li></ol><h3>測試中</h3><figure><img src='/images/manual-13-bearing-progress_c.png' alt='測試中' width='1640' height='902' loading='lazy'></figure><ol><li>「階段」— 看目前的步驟</li><li>「當前 RPM」— 看即時轉速</li><li>進度條 — 看目前進度</li></ol><h3>看結果</h3><figure><img src='/images/manual-13-bearing-result_c.png' alt='測試結果' width='1640' height='884' loading='lazy'></figure><ol><li>「起始 RPM」— 斷電前的轉速</li><li>「完全靜止時間」— 從斷電到停止的秒數</li><li>「量測溫度」— 供核對</li></ol><p><b>注意</b></p><ul><li>需轉速感測正常才能量測。</li><li>只顯示時間；請拿同一顆不同時期、或不同馬達的時間互相比較。</li><li>建議測 2～3 次看重複性。</li></ul>"
            )},
            {"id": "brush", "t": "十四、電刷接觸穩定測試", "html": (
                "<div class='manual-note'>看電刷與整流子的接觸穩不穩，任何版本可用。波形越穩＝接觸越穩。<br><b>相對比較工具，不設絕對誤差。</b></div><h3>開始測試</h3><figure><img src='/images/manual-14-brush_c.png' alt='電刷接觸穩定測試' width='1640' height='622' loading='lazy'></figure><ol><li>「開始測試」— 按下後全程自動</li></ol><h3>測試中</h3><figure><img src='/images/manual-14-brush-progress_c.png' alt='測試中' width='1640' height='792' loading='lazy'></figure><ol><li>狀態 — 顯示「數據收集中」</li><li>進度條 — 看目前進度</li></ol><h3>看結果</h3><figure><img src='/images/manual-14-brush-result_c.png' alt='測試結果' width='1640' height='1294' loading='lazy'></figure><ol><li>落點圖 — 越平順＝接觸越穩</li><li>「平滑」— 拖曳調整曲線的平滑程度（1～10）</li><li>「原始雲」— 勾選後顯示原始資料的分布</li><li>量測溫度 — 供核對</li><li>「確定」— 關閉結果</li></ol><p><b>注意</b></p><ul><li>同一顆馬達不同時期比，或同型號不同顆比；不要看絕對數值。</li><li>按「確定」後這次的圖形會清除，需要保留請先截圖。</li></ul>"
            )},
            {"id": "tamiya", "t": "十五、田宮馬達規格", "html": (
                "<div class='manual-note'>內建 15 款田宮 Mini 4WD® 馬達的官方規格速查表。</div><figure><img src='/images/manual-15-tamiya_c.png' alt='田宮馬達規格' width='1640' height='1432' loading='lazy'></figure><ol><li>Mini 4WD PRO 系列（雙軸）— 6 款</li><li>Mini 4WD 標準系列（單軸）— 9 款</li></ol><p><b>注意</b></p><ul><li>表列數值為田宮官方公布之推薦負載下數據；以田宮發表之最新規格為準。</li><li>Ultra-Dash 與 Plasma-Dash 於官方賽事禁用。</li><li>本產品與株式會社田宮（TAMIYA）無任何關聯，亦未受其授權、贊助或背書。</li></ul>"
            )},
            {"id": "settings", "t": "十六、系統設定", "html": (
                "<div class='manual-note'>機器的各項設定。系統運轉中此頁只留「回首頁」可按。</div><h3>語言、馬達與底盤、使用者、WiFi</h3><figure><img src='/images/manual-16-settings-1_c.png' alt='系統設定（一）' width='1640' height='2028' loading='lazy'></figure><ol><li>「語言 / Language」— 選語言後按「確定」，系統重新啟動約 10 秒</li><li>「馬達與底盤」— 選馬達型號與實車底盤，全機共用</li><li>「使用者設定」— 填名稱與國家，寫入每筆紀錄</li><li>「WiFi 設定」— 改熱點名稱與密碼，儲存後須重新連線</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>語言</td><td>中文（繁體）／English／日本語</td><td>中文（繁體）</td></tr><tr><td>馬達型號</td><td>田宮 15 款</td><td>Hyper-Dash PRO</td></tr><tr><td>底盤</td><td>田宮 21 款，依型號軸型列出</td><td></td></tr><tr><td>名稱／國家</td><td>各 32 字以內</td><td><code>--</code></td></tr><tr><td>SSID 名稱</td><td>1～32 字</td><td>MotorTester</td></tr><tr><td>密碼</td><td>8～32 字元</td><td>12345678</td></tr></tbody></table><h3>溫度、平均轉速與校正</h3><figure><img src='/images/manual-16-settings-2_c.png' alt='系統設定（二）' width='1640' height='2994' loading='lazy'></figure><ol><li>「溫度校正」— 顯示溫度與實際有偏差時填補償值</li><li>「高溫鎖定」— 設定高溫鎖定溫度</li><li>「平均轉速設定」— 選容差</li><li>「模組校正」— 拆下馬達後執行（見下）</li><li>「端子電壓校正」— 用三用電表校正輸出電壓（見下）</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th><th>預設</th></tr></thead><tbody><tr><td>校正 offset</td><td>−20～+20 °C</td><td>0</td></tr><tr><td>高溫鎖定溫度</td><td>25～60 °C</td><td>50</td></tr><tr><td>容差</td><td>120～600 RPM</td><td>240</td></tr></tbody></table><h3>模組校正</h3><figure><img src='/images/manual-art-16-modcal.png' alt='拆下馬達' width='1640' height='520' loading='lazy'></figure><ol><li>馬達 — 從治具上取下</li><li>機器 — 端子上不接任何東西</li></ol><figure><img src='/images/manual-16-modcal-confirm_c.png' alt='模組校正確認' width='1640' height='512' loading='lazy'></figure><ol><li>提示 — 確認馬達已取下</li><li>確認 — 按下後機器自行運轉約 3 分鐘，完成顯示「校正完成, 已自動套用」</li></ol><h3>端子電壓校正</h3><figure><img src='/images/manual-art-16-termv.png' alt='電表量測示意' width='1640' height='520' loading='lazy'></figure><ol><li>機器 — 端子上不裝馬達</li><li>馬達端子 — 量測的位置</li><li>三用電表 — 量直流電壓</li></ol><figure><img src='/images/manual-16-termv_c.png' alt='端子電壓校正' width='1640' height='1002' loading='lazy'></figure><ol><li>電壓 — 選 1～4 V</li><li>轉向 — 選正轉或反轉</li><li>「啟動 (輸出 10 秒)」— 按下後系統輸出 10 秒</li><li>「剩餘」— 看還剩幾秒</li><li>表格 — 把電表讀值填入對應的格子（共 8 格）</li><li>「儲存」— 8 格都填完後按下</li><li>「回復預設」— 回到未校正狀態</li></ol><h3>升級、更新、查驗與其他</h3><figure><img src='/images/manual-16-settings-3_c.png' alt='系統設定（三）' width='1640' height='1858' loading='lazy'></figure><ol><li>「版本升級」— 看授權狀態；M1 版可在此取得授權</li><li>「軟體更新」— 看目前版本，按「檢查更新」取得新版</li><li>「正版查驗」— 看「設備 ID」，可到官方網站查驗</li><li>「RGB 狀態燈使用情境設定」— 按「設定」進入燈光設定</li><li>「工程模式」— 技術人員專用</li></ol><h3>取得授權（M1 升 Pro）</h3><figure><img src='/images/manual-16-upgrade-m1_c.png' alt='M1 版的版本升級' width='1640' height='512' loading='lazy'></figure><ol><li>「設備 ID」— 這台機器的識別碼</li><li>「取得授權」— 按下後選 WiFi 連網（先前連過的 WiFi 在範圍內時自動連線，不必再選）</li></ol><figure><img src='/images/manual-16-wifi-login_c.png' alt='選擇 WiFi' width='1640' height='1752' loading='lazy'></figure><ol><li>WiFi 清單 — 選家裡的 WiFi 並輸入密碼</li><li>「重新掃描」— 找不到時再掃一次</li><li>「返回」— 回「系統設定」</li></ol><figure><img src='/images/manual-16-license_c.png' alt='掃碼結帳' width='1640' height='1994' loading='lazy'></figure><ol><li>QR Code — 用另一台有外網的裝置掃碼結帳</li><li>「授權偵測狀態」— 付款成功後自動解鎖，最長等待 10 分鐘</li></ol><h3>軟體更新</h3><ol><li>在「軟體更新」按「檢查更新」</li><li>選 WiFi 連網（畫面同上方的選擇 WiFi；先前連過的 WiFi 在範圍內時自動連線）</li><li>有新版時自動下載並重新啟動，頁面自動重新載入</li></ol><h3>WiFi 列表</h3><figure><img src='/images/manual-16-settings-4_c.png' alt='系統設定（四）' width='1640' height='950' loading='lazy'></figure><ol><li>已記憶的 WiFi — 最多 8 組；每組可按「修改密碼」</li><li>「新增 WiFi」— 預先儲存一組 WiFi</li><li>「清空 WiFi 列表」— 轉手設備前使用，不影響 Pro 授權</li><li>「回首頁」— 回首頁</li></ol><figure><img src='/images/manual-16-wifi-add_c.png' alt='新增 WiFi' width='1640' height='1994' loading='lazy'></figure><ol><li>掃描到的 WiFi — 點選要儲存的那一個</li><li>SSID — 也可手動輸入（含隱藏網路）</li><li>密碼 — 輸入這組 WiFi 的密碼</li><li>「儲存」— 存入列表</li></ol><h3>RGB 狀態燈</h3><figure><img src='/images/manual-16-rgb_c.png' alt='RGB 狀態燈設定' width='1640' height='4256' loading='lazy'></figure><ol><li>「輸出位置」— 選「面板」「面板 + 內建」或「內建」</li><li>「亮度」— 拖曳滑桿</li><li>「預覽」— 試 5 秒，不儲存</li><li>「套用」— 儲存</li><li>「狀態」— 選這一組對應的系統狀態</li><li>「模式」— 選「常亮」「閃爍」或「呼吸燈」</li></ol><table class='manual-table'><thead><tr><th>欄位</th><th>範圍</th></tr></thead><tbody><tr><td>亮度</td><td>0～100%</td></tr><tr><td>狀態</td><td>無／待機／運轉中／冷卻中／高溫停止／暫停</td></tr><tr><td>模式</td><td>常亮／閃爍／呼吸燈</td></tr><tr><td>組數</td><td>5 組，由上而下比對</td></tr></tbody></table><p><b>注意</b></p><ul><li>當前溫度高於高溫鎖定溫度 5 °C 以上持續 10 秒，或溫度感測器發出警報，即進入高溫鎖定，須按「歸零」解除。</li><li>型號與底盤軸型不符時，「AI 智慧磨合(beta)」「馬達磨合程式」「馬達測試程式」都無法啟動。</li><li>模組校正忘記拆馬達會自動中止。</li><li>端子電壓校正在裝著馬達或負載時儲存會被拒絕。</li><li>更新過程勿關電源或瀏覽器；中途斷電會自動回到舊版。</li><li>退費後機器連網時自動退回 M1。</li><li>忘記熱點密碼見「十八、WiFi 重設」。</li></ul>"
            )},
            {"id": "safety", "t": "十七、安全與保護", "html": (
                "<h3>運轉中的自動防線</h3><p>機器在任何驅動馬達的程序中全程自動監測，異常時立即停止並跳出「運轉已停止」說明框。</p><figure><img src='/images/manual-17-fault_c.png' alt='「運轉已停止」說明框' width='1640' height='470' loading='lazy'></figure><ol><li>標題 — 顯示「運轉已停止」</li><li>說明 — 寫出停止的原因與處理方式</li><li>「確定」— 按下後關閉說明框</li></ol><table class='manual-table'><thead><tr><th>保護</th><th>觸發時機</th><th>反應</th></tr></thead><tbody><tr><td>未偵測到馬達</td><td>通電但無馬達電流（未裝或接線鬆脫）</td><td>3 秒內停</td></tr><tr><td>馬達卡住</td><td>高電流但不轉</td><td>5 秒內停</td></tr><tr><td>讀不到轉速訊號</td><td>馬達有電流但轉速持續為 0（馬達未上治具或感測器異常）</td><td>4 秒內停</td></tr><tr><td>輸出短路</td><td>輸出端子近乎短路</td><td>緊急停止（0.15 秒內）</td></tr><tr><td>高溫</td><td>溫度感測器發出警報，或當前溫度高於高溫鎖定溫度 5 °C 以上持續 10 秒</td><td>停止並鎖定，須按「歸零」解除</td></tr></tbody></table><ul><li>前四項觸發時蜂鳴器響 4 長聲，排除問題後可直接重新啟動；高溫為 5 短聲，須按「歸零」解除（見下表）。</li><li>供電不足時頂部出現警示，可能無法達到設定電壓。</li></ul><figure><img src='/images/manual-17-banners_c.png' alt='頂部的兩條警示' width='1640' height='442' loading='lazy'></figure><ol><li>「AP 密碼仍為預設」橫幅 — 點一下進「系統設定」改密碼</li><li>供電不足警示 — 換成符合規格的電源供應器</li></ol><h3>機器層級的保護機制</h3><table class='manual-table'><thead><tr><th>機制</th><th>行為</th></tr></thead><tbody><tr><td>高溫保護</td><td>立即停馬達、嗶 5 聲並鎖定；溫度降回後須按「歸零」才解除，仍高溫時按「歸零」會再次鎖定。鎖定期間首頁只能進「馬達磨合程式」與「馬達測試程式」，操作頁只能按「歸零」與「回首頁」</td></tr><tr><td>緩啟動／緩停止</td><td>啟動 5 秒逐步升壓，停止 3 秒逐步降壓</td></tr><tr><td>電流上限</td><td>量測上限 4 A，超過時讀值封頂（不停機；長時間高電流可能觸發高溫保護）</td></tr><tr><td>開機保護</td><td>新版開機連續失敗時自動切回上一版</td></tr><tr><td>主程式無回應保護</td><td>自動切斷馬達輸出並跳出說明，可直接再次啟動；持續沒有回應則自動重新啟動，重新連線後提示一次</td></tr></tbody></table><figure><img src='/images/manual-17-overheat_c.png' alt='高溫鎖定時的畫面' width='1640' height='1374' loading='lazy'></figure><ol><li>「高溫鎖定」— 右上角的狀態標示</li><li>狀態列 — 顯示「高溫停止 — 請按歸零解除」</li><li>「歸零」— 溫度降回後按下，解除鎖定</li></ol><div class='manual-note'><b>電源供應器使用安全（務必遵守）</b><br>本機須使用 <b>DC 5 V／6 A 以上</b>、具安規認證的電源供應器。<br><b>使用規格不符的電源供應器（電壓過高、劣質、無安規認證等），將導致機器損壞，並有引發火災的危險。</b><br><b>因使用不符規格電源供應器所造成的機器故障或損害，不予保固。</b><br>勿使用來路不明或改裝電源。</div>"
            )},
            {"id": "wifireset", "t": "十八、WiFi 重設（救援）", "html": (
                "<div class='manual-note'>忘記熱點名稱或密碼時，把熱點重設回 <code>MotorTester</code>／<code>12345678</code>。</div><figure><img src='/images/manual-art-18-wifireset.png' alt='WiFi 重設示意' width='1640' height='480' loading='lazy'></figure><ol><li>機器上的 RESET 按鍵 — 持續按住 5 秒</li><li>蜂鳴器 — 嗶 10 聲</li><li>機器 — 自動重新啟動</li><li>手機、平板或電腦 — 用預設的名稱與密碼重新連線</li></ol><p>只重設熱點名稱與密碼；磨合參數、各項校正與設定、Pro 授權、歷史紀錄、健康指紋、RGB 設定、已記憶的 WiFi 全部保留。</p>"
            )},
            {"id": "faq", "t": "十九、常見問題", "html": (
                "<p><b>Q：更新後，馬達轉向跟以前相反了？</b><br>A：v3.10.1 起修正了方向的標示，現在畫面上的正轉就是馬達的正轉。治具、貼紙或筆記上標了方向的請一併更正。</p><p><b>Q：健康檢測提示「本次磁力讀值不可信」，但我這顆是新的？</b><br>A：先清潔整流子與電刷再測一次。<b>請勿往馬達內噴油</b>，油爬到整流子會讓所有電氣量測失真。</p><p><b>Q：為什麼 AI 智慧磨合比以前跑得久？</b><br>A：現在單場磨到這顆的最佳狀態才停。多數馬達約 1.5～2 小時，時間上限建議留 3h。</p><p><b>Q：AI 智慧磨合的「啟動」是灰的？</b><br>A：三種情況，畫面都會寫原因：選到暫不支援的型號；型號與底盤軸型不符；機器正在運轉或高溫鎖定中。</p><p><b>Q：扭力預測圖裡我的線在標準線下面，是壞掉了嗎？</b><br>A：不一定。同型號個體差異本來就大，線略低於標準線很常見。</p><table class='manual-table'><thead><tr><th>問題</th><th>處理</th></tr></thead><tbody><tr><td>開機沒嗶聲</td><td>確認電源為 5 V</td></tr><tr><td>連得上但網頁打不開</td><td>確認網址開頭是 <code>http://</code>；關閉行動數據；重新整理</td></tr><tr><td>出現「動作超時無回應, 請重試」</td><td>多半是 WiFi 不穩，重新整理網頁後再試</td></tr><tr><td>長時間磨合中裝置斷線</td><td>重新連上機器的 WiFi 並重新整理；磨合在機器端持續進行</td></tr><tr><td>忘記熱點密碼</td><td>見「十八、WiFi 重設」</td></tr><tr><td>響 4 長聲自動停機</td><td>依畫面原因排除後直接重新啟動</td></tr><tr><td>出現「主程式短暫無回應，馬達輸出已自動切斷」或「機器已自動重新啟動」</td><td>這是保護動作，不是馬達的問題；按確定後可直接再次啟動，反覆發生請拔掉電源重新上電</td></tr><tr><td>一啟動幾秒就自動停</td><td>看畫面原因：馬達沒接好、卡轉或短路；並檢查供電</td></tr><tr><td>馬達在轉但轉速顯示 0</td><td>檢查反射盤與治具對位；避免強光直射感測區</td></tr><tr><td>高溫鎖定解不開</td><td>待溫度降下來再按「歸零」</td></tr><tr><td>轉速模式階段標「未達標」</td><td>調低目標轉速；檢查治具與感測器</td></tr><tr><td>AI 智慧磨合一場就好了嗎</td><td>是，顯示磨合完成即可上場</td></tr><tr><td>不知道磨過沒的馬達要先磨嗎</td><td>建議直接用 AI 智慧磨合；已磨好的會很快結束</td></tr><tr><td>特性量測要跑好幾分鐘，正常嗎</td><td>正常，全程約 6～7 分鐘</td></tr><tr><td>3 趟一致性數值偏大</td><td>檢查馬達是否夾緊後重測；全新馬達天生偏大</td></tr><tr><td>支援哪些馬達</td><td>田宮 Mini 4WD® 130 型馬達（單軸、雙軸）</td></tr><tr><td>電源供應器有什麼要求</td><td>DC 5 V／6 A 以上、具安規認證；供電不足時介面會出現警示，常見於線材過細或小瓦數電源供應器。<b>規格不符的電源會損壞機器並有火災風險，且不予保固</b>（見十七）</td></tr><tr><td>取得授權卡在連線</td><td>重新輸入 WiFi 密碼或換一個有外網的 WiFi</td></tr><tr><td>Pro 退費後</td><td>機器連網時自動退回 M1</td></tr><tr><td>出現「AP 密碼仍為預設」橫幅</td><td>到「WiFi 設定」改密碼</td></tr><tr><td>量測資料會上傳嗎</td><td>不會；只有你主動分享的紀錄會進全球資料庫</td></tr><tr><td>歷史紀錄滿 50 筆會怎樣</td><td>預設自動覆蓋最舊一筆（可在「管理」關閉）；重要紀錄請先匯出</td></tr><tr><td>軟體更新會清掉紀錄嗎</td><td>不會</td></tr><tr><td>更新失敗會不能用嗎</td><td>不會，會自動回到前一版</td></tr><tr><td>待機可拔電源嗎</td><td>可以；請等馬達完全停止、畫面沒有「套用中」、沒有更新進行中</td></tr><tr><td>顯示無法啟動（系統忙碌或高溫）</td><td>等目前的程序結束或按「停止」後再操作</td></tr><tr><td>顯示無法啟動（電流感測器異常）</td><td>斷電重開；仍出現請聯絡客服</td></tr><tr><td>備註或名稱裡的符號被換掉</td><td><code>\" \\ { } [ ]</code> 會自動換成相近的符號</td></tr></tbody></table>"
            )},
            {"id": "physics", "t": "二十、物理知識", "html": (
                "<div class='manual-note'>量測與磨合中會遇到的名詞，白話說明。</div><table class='manual-table'><thead><tr><th>名詞</th><th>白話說明</th></tr></thead><tbody><tr><td>穩態</td><td>磨合指標不再進步的狀態，也就是磨好了</td></tr><tr><td>磨合黃金點</td><td>進步剛好吃完、損耗尚未開始的最佳停手點；每顆都不同</td></tr><tr><td>判停標準</td><td>每個磨合階段何時往下走的依據</td></tr><tr><td>換階</td><td>磨合從一個階段進入下一個階段</td></tr><tr><td>穩定電壓</td><td>階段判定穩定當下馬達的實得電壓</td></tr><tr><td>穩定容差</td><td>判定夠穩所允許的波動範圍；越小把關越嚴</td></tr><tr><td>起轉電壓</td><td>讓馬達從靜止開始轉動所需的最低電壓；越低越順</td></tr><tr><td>換向火花</td><td>電刷在整流子上切換電流時的微小電弧；接觸面越順火花越小</td></tr><tr><td>退磁</td><td>磁鐵磁力不可逆地變弱；磨到黃金點就停，多磨是壽命的消耗</td></tr><tr><td>假導通</td><td>導電磨合油造成數值特別漂亮的假象，不是真實磨合</td></tr><tr><td>KV 值</td><td>目前轉速 ÷ 馬達電壓（rpm/V）</td></tr><tr><td>馬達內耗</td><td>馬達空轉時自己吃掉的電；越低越好，但不是無限低</td></tr><tr><td>扭力預測圖</td><td>把這顆的推算扭力和官方標準畫在同一張圖</td></tr><tr><td>I0（無載電流）</td><td>馬達空轉時的電流；同轉速下越低越順</td></tr><tr><td>T_loss（損耗轉矩）</td><td>馬達內部自己吃掉的轉矩；越低越好</td></tr><tr><td>Tc（庫倫摩擦）</td><td>損耗中與轉速無關的那一份</td></tr><tr><td>Km（品質因數）</td><td>同樣的電能換到多少扭力；跨型號可比</td></tr><tr><td>損耗擬合 R²</td><td>越接近 1 這筆數據越可信</td></tr><tr><td>3 趟一致性</td><td>三趟量測的 I0 最大差異</td></tr><tr><td>自然漂移</td><td>同一顆每次量的數值略有不同，屬正常；看趨勢不比單點</td></tr><tr><td>系統性差異</td><td>不同機器、治具、供電造成的整體偏移；同一台機器前後比最可靠</td></tr><tr><td>軸承阻力</td><td>軸與軸承之間的機械摩擦</td></tr><tr><td>電刷接觸穩定</td><td>電刷與整流子接觸的穩定程度</td></tr><tr><td>漣波</td><td>電流上細小的快速波動；越平穩代表電刷貼合越好</td></tr></tbody></table>"
            )},
            {"id": "leds", "t": "二十一、狀態燈號與聲響提示", "html": (
                "<h3>狀態燈（預設配置，可在「RGB 狀態燈使用情境設定」修改）</h3><figure><img src='/images/manual-art-21-leds.png' alt='狀態燈示意' width='1640' height='728' loading='lazy'></figure><ol><li>高溫鎖定 — 紅色閃爍；降溫後按「歸零」</li><li>冷卻中 — 綠色呼吸</li><li>暫停 — 橘色快閃；按「恢復運轉」續磨</li><li>待機 — 藍色呼吸</li><li>運轉中 — 綠色閃爍</li><li>燈滅 — 沒有對應的狀態或已關閉</li></ol><h3>聲響（不可自訂）</h3><figure><img src='/images/manual-art-21-beeps.png' alt='聲響示意' width='1640' height='832' loading='lazy'></figure><ol><li>3 短 1 長 — 開機完成</li><li>2 聲 — 量測或測試完成</li><li>3 聲 — 磨合完成</li><li>1 長聲 — 磨合依設定暫停，等你按「恢復運轉」</li><li>5 短聲 — 高溫鎖定</li><li>4 長聲 — 馬達故障停機，畫面同步顯示原因</li><li>10 聲 — WiFi 重設觸發，隨後自動重新啟動</li></ol><p class='manual-contact'><b>回報問題</b><br>請一併提供：軟體版本（「系統設定」的「軟體更新」）、版本（首頁標題的 M1 或 PRO）、問題畫面截圖、是否在運轉中、重現步驟。客服：<b>motorlab.tw@gmail.com</b></p>"
            )},
        ],
        "en": [
            {"id": "precautions", "t": "0. Read Before Use: Safety Instructions", "html": (
                "<div class='manual-note'><b>Read this chapter carefully before first use. The user bears sole responsibility for any personal injury, property damage, or damage to the machine resulting from failure to follow these safety instructions, and such damage is not covered by the warranty.</b></div><h3>Power Supply Safety</h3><ul><li>This machine must be powered by a <b>safety-certified</b> power supply rated <b>5 V DC / 6 A or higher</b>.</li><li><b>Using a power supply that does not meet the specification (excessive voltage, poor quality, no safety certification, unknown origin, or modified) will damage the machine and creates a fire hazard; the resulting faults or damage are not covered by the warranty.</b></li><li>Do not continue to use the machine if the power cable or connector is damaged, hot, or gives off an unusual odor.</li></ul><h3>Safety While Running (Motor Rotating at High Speed)</h3><ul><li><b>While the motor is running, never touch the shaft, gears, or reflector disc with hands, tools, or any object</b> — high-speed rotation can cause cuts, entanglement, and injuries from objects being flung off.</li><li>Before running, confirm that the motor is <b>securely mounted on the fixture</b>; an unsecured motor may fly off when rotating at high speed.</li><li>Keep <b>face, hair, loose clothing, and jewelry</b> away from a running motor.</li><li>The motor and surrounding parts become <b>hot enough to burn</b> after running; do not touch them with bare hands immediately after stopping.</li><li>If abnormal noise, odor, smoke, or sparks occur during running, <b>disconnect power immediately</b> and inspect.</li></ul><h3>Environmental Safety</h3><ul><li><b>This machine is not waterproof</b>: use and store it <b>away from water, moisture, and rain</b>; do not let liquids (water, oil, beverages) splash onto the housing or circuitry.</li><li>Place it on a <b>level, sturdy, heat-resistant, non-flammable</b> tabletop; do not operate it on carpet, paper, or flammable materials.</li><li>Keep the surroundings <b>ventilated for heat dissipation</b> and do not cover the ventilation openings of the housing; do not operate for long periods in an enclosed, hot environment.</li><li>Keep away from open flame, heat sources, and direct sunlight.</li></ul><h3>Handling Safety</h3><ul><li><b>Children must use the machine under adult supervision</b>; the parts and motor include small items and sharp edges, so do not let young children handle them unattended.</li><li>Do not disassemble or modify the machine or its circuitry; do not use this machine to drive any motor or load other than those specified.</li><li><b>The terminals are for connecting a motor only</b>; do not connect a battery, power source, or other load, to avoid short-circuit damage.</li><li><b>Unplug the power supply</b> when the machine will not be used for an extended period.</li></ul><h3>Measurement Repeatability (Same Machine, Same Motor, Across Sessions)</h3><table class='manual-table'><thead><tr><th>Item</th><th>Repeatability</th></tr></thead><tbody><tr><td>Magnetism-related values</td><td>±5%</td></tr><tr><td>Internal-loss-related values</td><td>±3%</td></tr><tr><td>Speed</td><td>±1%</td></tr><tr><td>Torque prediction</td><td>±10%</td></tr><tr><td>Bearing full-stop time</td><td>±10% (approx. ±0.2 s)</td></tr><tr><td>Brush dot chart</td><td>No absolute specification</td></tr></tbody></table><div class='manual-note'><b>If a change does not exceed the ranges in the table above, treat it as measurement scatter for now.</b></div><h3>Notes on Measurement Data</h3><ul><li>Data from this machine is <b>intended only for before/after comparison and relative comparison on the same machine</b>; data from different equipment differs systematically, so <b>do not compare it directly with other people's data or published commercial data</b>.</li><li>Do not use <b>conductive break-in oil</b> when measuring (it distorts the readings; see 5. Motor Break-in).</li><li><b>Temperature affects measurement data; all measurement data is for reference only.</b> Each result page shows the \"Measured temp.\" of that run; when comparing the same motor across days or seasons, check the temperature as well. The larger the temperature difference, the less comparable the numbers.</li></ul><div class='manual-note'>This machine has multiple built-in automatic protections (see 17. Safety and Protection), but these are aids and <b>do not replace safe operation and supervision by the user</b>.</div>"
            )},
            {"id": "start", "t": "1. Quick Start", "html": (
                "<div class='manual-note'><b>Confirm before connecting power</b>: this machine must be powered by a safety-certified power supply rated <b>5 V DC / 6 A or higher</b>. <b>Using a power supply that does not meet the specification will damage the machine and may even cause a fire, and is not covered by the warranty</b> (see 0. Read Before Use and 17. Safety and Protection).</div><h3>Connect the Power Supply and Motor</h3><figure><img src='/images/manual-art-01-setup.png' alt='Wiring diagram' width='1640' height='680' loading='lazy'></figure><ol><li>Power supply — Connect it to the machine; the indicator light turns on and the power-on beep sounds</li><li>Machine — Place it on a level, heat-resistant tabletop</li><li>Motor — Mount it securely on the fixture</li><li>Phone, tablet, or computer — Used to operate the machine</li></ol><h3>Connect and Complete the Two First-Time Settings</h3><ol><li>Connect your device's WiFi to \"MotorTester\" (default password <code>12345678</code>)</li><li>Open <code>http://10.10.10.1/</code> in a browser (see 2. Connection)</li><li>Go to \"WiFi Settings\" under \"Settings\" and change the password to a strong one; otherwise anyone can connect and operate the machine (see 16. Settings)</li><li>Go to \"Module Calibration\" under \"Settings\", <b>remove the motor first</b>, then run it once; fully automatic, about 3 minutes (see 16. Settings)</li></ol>"
            )},
            {"id": "connect", "t": "2. Connection", "html": (
                "<div class='manual-note'>Operate the machine from the browser on a phone, tablet, or computer; no software installation is required.</div><h3>Connect to the Machine</h3><figure><img src='/images/manual-art-02-connect.png' alt='Connection diagram' width='1640' height='520' loading='lazy'></figure><ol><li>Phone, tablet, or computer — Open the WiFi settings</li><li>The machine's WiFi hotspot — Select \"MotorTester\" and enter the password</li><li>Machine — The hotspot has no internet access; when your device reports \"No internet\", choose to stay connected</li><li>Browser address bar — Enter <code>http://10.10.10.1/</code> (it begins with http, not https)</li></ol><table class='manual-table'><thead><tr><th>Item</th><th>Details</th></tr></thead><tbody><tr><td>URL</td><td><code>http://10.10.10.1/</code></td></tr><tr><td>Default hotspot name / password</td><td><code>MotorTester</code> / <code>12345678</code></td></tr><tr><td>Device</td><td>Phone, tablet, or laptop</td></tr><tr><td>Connections</td><td>Only one device can operate at a time</td></tr></tbody></table><h3>Add a Shortcut (No Need to Type the URL Each Time)</h3><p>First connect to the machine's WiFi and open the control interface, then add a shortcut according to your device; afterward, tap the icon to enter.</p><figure><img src='/images/manual-art-02-shortcut-phone.png' alt='Adding a shortcut on a phone or tablet' width='1640' height='500' loading='lazy'></figure><ol><li>Browser menu — Open it (the Share button of Safari on iPhone / iPad; the browser menu on Android)</li><li>Menu item — Select \"Add to Home Screen\" (\"Add to Home screen\" on Android)</li><li>Icon on the home screen — Tap it afterward to enter directly</li></ol><figure><img src='/images/manual-art-02-shortcut-pc.png' alt='Adding a shortcut on a computer' width='1640' height='480' loading='lazy'></figure><ol><li>Browser menu — Open it</li><li>Menu item — Select \"Create shortcut\" or \"Install as app\"</li><li>Icon on the desktop — Click it afterward to enter directly</li></ol><p>On a computer, you can also drag the URL from the address bar to the desktop. Save the URL as <code>http://10.10.10.1/</code>.</p><h3>Single Connection (Switching Between Devices)</h3><figure><img src='/images/manual-art-02-single.png' alt='Single-connection diagram' width='1640' height='560' loading='lazy'></figure><ol><li>The device that connected first — Shows \"Taken over by another device. Refresh this page to reconnect.\" and the screen stops updating</li><li>The device that connected later — Automatically becomes the operating device</li><li>Machine — A break-in or test in progress is not affected by switching devices</li></ol><p>To switch back to the original device, refresh the page on that device.</p>"
            )},
            {"id": "home", "t": "3. Home Page", "html": (
                "<div class='manual-note'>The entry point to all functions. The title shows <code>MotorLab M1</code> or <code>MotorLab PRO</code>.</div><figure><img src='/images/manual-03-home_e.png' alt='Home page' width='1640' height='1052' loading='lazy'></figure><ol><li>Title — Shows the current edition (M1 or PRO)</li><li>\"Motor Characterization\" — Measures the motor's characteristic parameters and losses (see Section 4)</li><li>\"Motor Break-in\" — Break in with your own recipe (see Section 5)</li><li>\"Motor Test\" — Single-stage real-time observation (see Section 9)</li><li>\"History\" — View, apply, and export break-in records (see Section 10)</li><li>\"AI Motor Health\" — Tracks how the condition of each motor changes; Pro (see Section 12)</li><li>\"AI Torque Prediction\" — Compares torque against the official standard; Pro (see Section 8)</li><li>\"AI Smart Break-in (beta)\" — One-touch fully automatic break-in; Pro (see Section 6)</li><li>\"Bearing Resistance Test\" — Measures bearing smoothness (see Section 13)</li><li>\"Brush Contact Stability Test\" — Shows how stable the brush contact is (see Section 14)</li><li>\"Global Database\" — Browse and download other users' records (see Section 11)</li><li>\"Tamiya Motor Specs\" — Quick reference for the official specifications (see Section 15)</li><li>\"Settings\" — The settings of the machine (see Section 16)</li><li>Connection status — Operation is possible only when \"Connected\" is shown</li></ol><h3>Home Page While Running</h3><figure><img src='/images/manual-03-home-running_e.png' alt='Home page while running' width='1640' height='1002' loading='lazy'></figure><ol><li>The function currently running — Only this button can be pressed</li><li>Other functions — Grayed out; wait for the current process to finish</li></ol><p><b>Notes</b></p><ul><li>On the M1 edition, the three Pro function buttons are gray; tapping one shows an upgrade prompt.</li></ul>"
            )},
            {"id": "charexp", "t": "4. Motor Characterization", "html": (
                "<div class='manual-note'>Fully automatic measurement of the motor's characteristic parameters and losses, for comparing motors of the same model with each other. The process is gentle and suitable for brand-new motors that have not been broken in.<br><b>Measurement error: ±5%</b></div><h3>Start a Measurement</h3><figure><img src='/images/manual-04-mchar_e.png' alt='Motor Characterization' width='1640' height='968' loading='lazy'></figure><ol><li>Direction — Select forward or reverse (default: forward)</li><li>\"Motor Model\" — Select the model of this motor</li><li>\"Note\" — Enter text for identification (optional)</li><li>\"Start Measurement\" — Press it; the entire process is automatic</li><li>\"Measurement History\" — View the results of previous measurements</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Direction</td><td>Forward / Reverse</td><td>Forward</td></tr><tr><td>Motor Model</td><td>15 Tamiya models + Other</td><td>Hyper-Dash PRO</td></tr><tr><td>Note</td><td>Up to 40 characters</td><td>Blank</td></tr></tbody></table><h3>During Measurement</h3><figure><img src='/images/manual-04-mchar-progress_e.png' alt='During measurement' width='1640' height='782' loading='lazy'></figure><ol><li>Status — Shows \"Collecting data\"; between segments shows \"Preparing next segment…\"</li><li>Progress bar — The full run takes about 6–7 minutes</li><li>\"Abort\" — Ends the measurement early</li></ol><h3>Read the Results</h3><figure><img src='/images/manual-04-mchar-result_e.png' alt='Measurement result' width='1640' height='1022' loading='lazy'></figure><ol><li>Selection focus — When comparing motors of the same model, look at I0 first</li><li>Result table — Each item is marked with a direction (higher better, lower better, reference, data quality)</li></ol><table class='manual-table'><thead><tr><th>Item</th><th>How to read it</th></tr></thead><tbody><tr><td>I0 (no-load current)</td><td>Lower is better at the same speed</td></tr><tr><td>Km (quality factor)</td><td>Higher is better</td></tr><tr><td>T_loss (loss torque)</td><td>Lower is better</td></tr><tr><td>Breakaway voltage</td><td>Reference only</td></tr><tr><td>Loss fit R²</td><td>The closer to 1, the more reliable</td></tr><tr><td>3-pass consistency (I0)</td><td>Numerical value only; interpret it yourself</td></tr><tr><td>Measurement temperature</td><td>For cross-checking</td></tr></tbody></table><h3>Measurement Records</h3><figure><img src='/images/manual-04-mrec_e.png' alt='Measurement records' width='1640' height='1540' loading='lazy'></figure><ol><li>Count — Up to 50 records; when full, the oldest is deleted automatically</li><li>A record — Saved automatically after each successful measurement</li><li>\"View\" — Shows the full result of this record</li><li>\"Delete\" — Removes this record</li></ol><figure><img src='/images/manual-04-mrec-detail_e.png' alt='Measurement record details' width='1640' height='904' loading='lazy'></figure><ol><li>Record name — Model plus note</li><li>Result table — Same content as when the measurement completed</li></ol><p><b>Notes</b></p><ul><li>Do not touch the motor during measurement; the progress bar advances from the very start, and brief stops between segments are normal.</li><li>Measuring the same motor again after break-in gives the most useful comparison; compare loss-related values at similar temperatures.</li><li>For a brand-new motor that has not been broken in, the 3-pass consistency value is inherently large; it converges when measured again after break-in is complete.</li><li>The first measurement after the motor has just been mounted or has cooled down may read high; use the second measurement onward.</li><li>A failed measurement shows \"Measurement failed (motor did not spin / lock timeout / overcurrent). Please retry.\"; if it fails repeatedly, check the alignment between the RPM sensor and the reflector disc.</li></ul>"
            )},
            {"id": "breakin", "t": "5. Motor Break-in (Two Modes)", "html": (
                "<div class='manual-note'>Extended running at low speed, so that the brushes seat against the commutator for optimal contact.</div><div class='manual-note'><b>Do not oil the bearings before break-in.</b> Oil reaching the brushes or commutator makes measurements inaccurate and also greatly prolongs break-in; apply oil after break-in is complete. (This also applies to AI Smart Break-in.)</div><table class='manual-table'><thead><tr><th>Mode</th><th>Suitable for</th><th>In one sentence</th></tr></thead><tbody><tr><td>Voltage Mode</td><td>Users with their own recipe</td><td>Each stage runs at a fixed voltage</td></tr><tr><td>Speed Mode (Beta)</td><td>Users who want to use speed as the reference</td><td>Each stage automatically regulates the speed to the set value</td></tr></tbody></table><p>For one-touch fully automatic break-in, use \"AI Smart Break-in (beta)\" (Pro; see Section 6).</p><h3>Break-in Page Overview</h3><figure><img src='/images/manual-05-breakin_e.png' alt='Motor Break-in page' width='1640' height='2524' loading='lazy'></figure><ol><li>Status bar — Shows whether the machine is currently idle, running, or cooling</li><li>Live data — Shows current, voltage, speed, KV, temperature, and the \"Stage Runtime\" in seconds</li><li>Mode — Select \"Voltage Mode\" or \"Speed Mode (Beta)\" (cannot be switched while running)</li><li>\"Motor Model\" — Select the model of this motor</li><li>\"Note\" — Enter text for identification (optional)</li><li>\"Stop Criterion\" — Select \"Time limit only\" or \"Smart stable\"</li><li>\"Break-in passes\" — Select 1–6 passes</li><li>Stage table — Set the parameters of each stage</li><li>\"Start\" — Starts break-in</li><li>\"Pause\" — Changes to \"Resume\" after pausing</li><li>\"Stop\" — Ends this break-in</li><li>\"Reset\" — Clears the previous display when idle</li><li>\"Home\" — Returns to the Home page; break-in continues in the background (cannot be pressed during cooling or while paused)</li></ol><h3>Set the Stage Table (Voltage Mode)</h3><figure><img src='/images/manual-05-breakin-table_e.png' alt='Stage table' width='1640' height='826' loading='lazy'></figure><ol><li>\"Break-in passes\" — Select how many passes to run</li><li>Estimated total duration — Shows how long the whole program will run</li><li>\"Volt V\" — Enter the voltage of this stage; 0 skips the stage</li><li>\"Dir\" — Select forward or reverse</li><li>\"Run s\" — Enter the run time of this stage in seconds</li><li>\"Cool s\" — Enter the cooling time after the stage ends, in seconds</li><li>\"Pause\" — Select ON to hold after this stage and wait for you</li><li>\"Stable Tol ±mA\" — Enter the allowable range for judging stability</li><li>\"Stable mA\" — Shows the result of this stage</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Stop Criterion</td><td>Time limit only / Smart stable</td><td></td></tr><tr><td>Break-in passes</td><td>1–6</td><td>1</td></tr><tr><td>Volt V</td><td>0 (skip), 0.6–4.0</td><td></td></tr><tr><td>Dir</td><td>Fwd / Rev</td><td></td></tr><tr><td>Run s</td><td>10–600</td><td>10</td></tr><tr><td>Cool s</td><td>10–600</td><td>10</td></tr><tr><td>Pause</td><td>ON / OFF</td><td>OFF</td></tr><tr><td>Stable Tol ±mA</td><td>2–50</td><td>50</td></tr></tbody></table><p>An input value outside the range is automatically changed to the upper or lower limit and flashes once as a notice; changes are applied automatically.</p><h3>Multi-Pass Break-in</h3><figure><img src='/images/manual-05-breakin-passes_e.png' alt='Multi-pass break-in' width='1640' height='1024' loading='lazy'></figure><ol><li>\"Break-in passes\" — Select 2 or more</li><li>Tabs — Switch to the pass to be edited</li><li>\"Copy this pass to all later passes\" — Copies the parameters of this pass to all later passes</li></ol><h3>Speed Mode (Beta)</h3><figure><img src='/images/manual-05-breakin-speed_e.png' alt='Speed Mode' width='1640' height='1324' loading='lazy'></figure><ol><li>\"Speed Mode (Beta)\" — Switches to Speed Mode</li><li>\"Stop Criterion\" — Select \"Strict\", \"Standard\", or \"Relaxed\"</li><li>\"Speed rpm\" — Enter the target speed of this stage; 0 skips the stage</li><li>\"Stable V\" — Shows the result of this stage; shows \"Not reached\" when the target speed cannot be attained</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th></tr></thead><tbody><tr><td>Speed rpm</td><td>0 (skip), 6000–30000, in steps of 1000</td></tr><tr><td>Stop Criterion</td><td>Strict (more thorough break-in, takes longer) / Standard / Relaxed (advances sooner)</td></tr></tbody></table><p>Direction, time, number of passes, and copying work the same as in Voltage Mode.</p><h3>While Running</h3><figure><img src='/images/manual-05-breakin-running_e.png' alt='While running' width='1640' height='2512' loading='lazy'></figure><ol><li>Status bar — Shows \"Running\" and the current stage</li><li>\"Current Stage\" — Shows which pass and which stage is running</li><li>\"Stage Runtime\" — Shows how many seconds this stage has run, and the total</li><li>Chart — Shows the trends of current and speed</li><li>Stage table — Locked while running; cannot be modified</li><li>\"Pause\" — Pauses after a soft stop</li><li>\"Stop\" — Ends after a soft stop; the record is marked as User aborted</li></ol><h3>Cooling Between Stages</h3><figure><img src='/images/manual-05-breakin-cooling_e.png' alt='Cooling' width='1640' height='2506' loading='lazy'></figure><ol><li>Status bar — Shows \"Cooling\"</li><li>\"Current Stage\" — Shows which stage the cooling belongs to</li><li>\"Stop\" — Can end the break-in during cooling</li><li>\"Home\" — Grayed out and cannot be pressed during cooling; restored on entering the next stage</li><li>\"Pause\" — Can still be pressed during cooling</li></ol><h3>Pause and Resume</h3><figure><img src='/images/manual-05-breakin-paused_e.png' alt='Paused' width='1640' height='2506' loading='lazy'></figure><ol><li>Status bar — Shows \"Paused\"</li><li>\"Resume\" — Continues from the point of interruption; while paused, only this button can be pressed</li></ol><h3>Stage Pause (the \"Pause\" Column of the Stage Table)</h3><figure><img src='/images/manual-05-breakin-hold_e.png' alt='Stage pause' width='1640' height='2586' loading='lazy'></figure><ol><li>Prompt — The machine sounds one long beep, then holds and shows \"Paused after pass x stage c as scheduled. Press Resume to start the next stage\"</li><li>\"Resume\" — Press it after inspecting the motor; the next stage then runs</li></ol><h3>Example: \"Pass-by-Pass Tolerance Tightening\" Break-in for a New Motor</h3><p>Set \"Stop Criterion\" to \"Smart stable\", with the stable tolerance going from wide to narrow, one step tighter per pass.</p><table class='manual-table'><thead><tr><th>Pass</th><th>Stable Tol ±mA</th><th>Run s (used as the upper limit)</th></tr></thead><tbody><tr><td>1</td><td>50</td><td>60</td></tr><tr><td>2</td><td>30</td><td>90</td></tr><tr><td>3</td><td>20</td><td>120</td></tr><tr><td>4</td><td>10</td><td>180</td></tr><tr><td>5</td><td>5</td><td>240</td></tr></tbody></table><table class='manual-table'><thead><tr><th>What you see</th><th>Next step</th></tr></thead><tbody><tr><td>Stages advance early</td><td>Tighten one step on the next pass</td></tr><tr><td>Almost all stages run the full time</td><td>Run the next pass again with the same tolerance</td></tr><tr><td>Most stages still advance early at the smallest tolerance</td><td>Break-in is complete</td></tr><tr><td>The same tolerance runs the full time on two consecutive passes</td><td>Stop here; do not tighten further</td></tr></tbody></table><div class='manual-note'>The degree of stability each motor can reach is inherently different; once the tolerance cannot be tightened further, more break-in does not help and instead adds wear.</div><p>Keep Cool s at 60 or more so that the motor actually cools down between passes.</p><p><b>Notes</b></p><ul><li>Sequence of each stage: Soft-start → Running → Soft-stop → Cooling → next stage; when everything is complete, the machine beeps 3 times and saves automatically to \"History\".</li><li>All settings are locked while running and while paused.</li><li>A pause has no time limit; after resuming, the seconds the stage has already run are retained.</li><li>The stage pause settings and the actual waiting time in seconds are written to the history record of that run; they are restored together when the recipe is applied.</li><li>In Speed Mode, each stage has a ramp-up period between its start and the start of timing; the higher the target speed, the longer it takes. This is normal.</li><li>Setting the stage pause of the last stage to ON has no effect; to end, resume first and then press \"Stop\".</li><li>Do not cut power during break-in: a power loss is treated as an abort, and neither the pause progress nor the data of the session is retained.</li><li>Overheating stops the run automatically and saves the record.</li><li>\"Stage Runtime\" accumulates only the seconds of full-speed running.</li></ul><div class='manual-note'><b>Do not use \"conductive lubricant\".</b> Break-in oil containing conductive carbon powder makes the speed rise instantly and the voltage drop instantly; that is an artifact of the carbon powder conducting temporarily, not a sign that the motor has been broken in, and the readings are distorted toward the optimistic side. If you have already used it, clean the motor thoroughly before mounting it on the machine for measurement. Ordinary trace lubrication of the bearings is not affected.</div>"
            )},
            {"id": "smartbreakin", "t": "6. AI Smart Break-in (beta) (Pro)", "html": (
                "<div class='manual-note'>One-touch fully automatic break-in: a single session breaks the motor in to its best condition and stops automatically.</div><h3>Start</h3><figure><img src='/images/manual-06-ab_e.png' alt='AI Smart Break-in' width='1640' height='1938' loading='lazy'></figure><ol><li>\"Motor Model\" — Select the model of this motor</li><li>\"Chassis\" — Select the chassis of the actual car, so that forward and reverse match the actual car</li><li>\"Time limit\" — Select \"Until done\", 2h, 3h, or 4h</li><li>\"Start\" — Press it; the process is fully automatic</li><li>\"Stop\" — Press it to end partway through</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Motor Model</td><td>15 models (of which the 7 carbon-brush models can be started; see the Notes below)</td><td></td></tr><tr><td>Chassis</td><td>Listed according to the shaft type of the model</td><td></td></tr><tr><td>Time limit</td><td>Until done / 2h / 3h / 4h</td><td>3h</td></tr></tbody></table><h3>During Break-in</h3><figure><img src='/images/manual-06-ab-running_e.png' alt='During break-in' width='1640' height='2070' loading='lazy'></figure><ol><li>Live information — Shows \"Round\", \"Phase\", \"Current variation\", and \"Total revolutions\"</li><li>\"Current Trend\" — One point per round</li><li>\"Stop\" — Stops immediately; the completed data remains on the screen</li></ol><h3>Completion</h3><figure><img src='/images/manual-06-ab-done_e.png' alt='Completion' width='1640' height='2382' loading='lazy'></figure><ol><li>Result message — Shows how this session ended</li><li>Before/after comparison — Shows \"Stopped by\", \"Current steadiness before\", and \"Current steadiness after\"</li><li>\"Current Trend\" — Shows the trend of the whole session</li></ol><table class='manual-table'><thead><tr><th>Result message</th><th>Meaning</th></tr></thead><tbody><tr><td>Break-in complete — this motor is now well run-in and ready to race</td><td>Normal completion</td></tr><tr><td>Time limit reached before completion — starting again runs a full new session</td><td>Time limit reached</td></tr><tr><td>Stopped by user</td><td>\"Stop\" was pressed</td></tr><tr><td>Safety cap reached, stopped</td><td>Automatic protection</td></tr><tr><td>Stopped on fault</td><td>See 17. Safety and Protection</td></tr></tbody></table><p><b>Notes</b></p><ul><li>Currently only the 7 carbon-brush models are supported (Hyper-Dash PRO / Mach-Dash PRO / Hyper-Dash 3 / Sprint-Dash / Power-Dash / Ultra-Dash / Plasma-Dash); the other 8 models show \"Smart break-in is not available for this model yet\", so use \"Motor Break-in\" instead.</li><li>When the model and the chassis shaft type do not match, \"Start\" is grayed out and \"Chassis does not match this motor shaft type. Please choose the chassis again\" is shown.</li><li>\"Chassis\" is the same setting as \"Motor and Chassis\" under \"Settings\".</li><li>Most motors take about 1.5–2 hours.</li><li>During the process, the motor alternating between forward and reverse, the speed varying between fast and slow, and brief stops partway are all normal; do not unplug the power.</li><li>For a new motor, it is normal for the points in the early part to go up first.</li><li>The curve and data show the current session only; they are cleared when \"Reset\" is pressed or a new session is started.</li><li>After normal completion, a prompt suggests creating a health fingerprint in \"AI Motor Health\".</li></ul>"
            )},
            {"id": "standardflow", "t": "7. Standard Break-in Workflow (Pre-Break-in Measurement → Break-in → Post-Break-in Measurement)", "html": (
                "<div class='manual-note'>To find out whether break-in was effective, follow this workflow.</div><figure><img src='/images/manual-art-07-flow_e.png' alt='Standard break-in workflow' width='1640' height='500' loading='lazy'></figure><h3>Route A — Using \"AI Smart Break-in (beta)\" (Pro)</h3><ol><li>\"AI Smart Break-in (beta)\" — Start it and let it run until it stops automatically</li><li>Completion screen — Check the result message and the before/after comparison (see Section 6)</li><li>Create a health fingerprint — Add the motor in \"AI Motor Health\" (see Section 12)</li></ol><h3>Route B — M1 Edition, or Break-in With Your Own Parameters</h3><ol start='4'><li>\"Motor Characterization\" — Measure once before break-in</li><li>\"Motor Break-in\" — Break in with your own recipe</li><li>\"Motor Characterization\" — Measure once more after break-in</li><li>\"History\" — Open the two records and compare them</li><li>Create a health fingerprint — On the Pro edition, recommended after break-in is complete (see Section 12)</li></ol><table class='manual-table'><thead><tr><th>What to look at</th><th>What an effective break-in looks like</th></tr></thead><tbody><tr><td>Breakaway voltage</td><td>Decreases</td></tr><tr><td>Km (quality factor)</td><td>Increases</td></tr><tr><td>I0 (no-load current), T_loss (loss torque)</td><td>May rise or fall; cannot be interpreted on their own</td></tr></tbody></table><p><b>Notes</b></p><ul><li>Right after break-in ends, wait a few minutes before the post-break-in measurement.</li><li>After break-in, do not use \"AI Torque Prediction\" to judge the effect of break-in: the predicted max torque usually decreases after break-in; this is normal and does not mean the motor has become weaker.</li><li>The no-load current of a clean new motor often rises after break-in, while that of a dirty or long-stored motor may fall; both are normal.</li></ul>"
            )},
            {"id": "torque", "t": "8. AI Torque Prediction (Pro)", "html": (
                "<div class='manual-note'>Estimates the torque of this motor using the official Tamiya specifications as the reference, and plots it on the same chart as the official standard.<br><b>Measurement error: ±10%</b></div><h3>Start a Prediction</h3><figure><img src='/images/manual-08-tp_e.png' alt='AI Torque Prediction' width='1640' height='818' loading='lazy'></figure><ol><li>\"Motor Model\" — Select the model of this motor; if the wrong model is selected, the result is meaningless</li><li>\"Note\" — Enter text for identification (optional)</li><li>\"Start Prediction\" — Press it; the entire process is automatic and takes about 90 s</li></ol><h3>During Prediction</h3><figure><img src='/images/manual-08-tp-progress_e.png' alt='During prediction' width='1640' height='820' loading='lazy'></figure><ol><li>Status — Shows \"Collecting data\"</li><li>Progress bar — Shows the current progress</li><li>\"Abort\" — Ends early</li></ol><h3>Read the Results</h3><figure><img src='/images/manual-08-tp-result_e.png' alt='Torque prediction result' width='1640' height='1966' loading='lazy'></figure><ol><li>\"Torque prediction chart\" — Compare the heights of the two lines, \"Tamiya Official\" and \"This Motor\"</li><li>Values — Shows \"Predicted max torque\", \"Average RPM\", \"Torque at rated speed\", \"Internal loss\", and the measurement temperature</li></ol><table class='manual-table'><thead><tr><th>Item</th><th>How to read it</th></tr></thead><tbody><tr><td>Torque prediction chart</td><td>Line below the standard line = weaker than the standard</td></tr><tr><td>Predicted max torque</td><td>The larger the number, the stronger the motor</td></tr><tr><td>Average RPM</td><td>For reference</td></tr><tr><td>Torque at rated speed</td><td>For comparing motors of the same model; the value in parentheses is the standard value</td></tr><tr><td>Internal loss</td><td>Lower is better</td></tr></tbody></table><p><b>Notes</b></p><ul><li>If the measurement does not complete, first check the motor mounting and the RPM sensor alignment, then retest.</li><li>This is a reference value, not a torque-meter measurement; its purpose is to compare different motors or the long-term change of the same motor.</li><li>Torque is inherent and cannot be changed by break-in; do not use it to judge the effect of break-in.</li><li>Different values for different units of the same model are normal unit-to-unit variation.</li><li>Run \"Motor Characterization\" once first (same model, same note) for the result to include \"Torque at rated speed\" and \"Internal loss\".</li><li>Do not touch the motor during the process; overheating aborts it automatically.</li></ul>"
            )},
            {"id": "test", "t": "9. Motor Test", "html": (
                "<div class='manual-note'>Single-stage real-time observation; nothing is written to the records.<br><b>Measurement error: ±1% (speed)</b></div><h3>Set Up and Start</h3><figure><img src='/images/manual-09-test_e.png' alt='Motor Test' width='1640' height='1304' loading='lazy'></figure><ol><li>\"Volt V\" — Enter the test voltage</li><li>Direction — Select forward or reverse</li><li>\"Time\" — Enter the run time in seconds</li><li>\"Stable Tol ±\" — Enter the allowable range for judging stability</li><li>Stop criterion — Select \"Time limit only\" or \"Smart stable\"</li><li>\"Start\" — Starts the test</li><li>\"Stop\" — Ends the test</li><li>\"Reset\" — Clears the previous display</li><li>\"Home\" — Returns to the Home page</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Volt V</td><td>0.6–4.0</td><td>1.0</td></tr><tr><td>Time</td><td>10–600 s</td><td>10</td></tr><tr><td>Stable Tol ±</td><td>2–50 mA</td><td>50</td></tr><tr><td>Stop criterion</td><td>Time limit only / Smart stable</td><td>Smart stable</td></tr></tbody></table><h3>During the Test</h3><figure><img src='/images/manual-09-test-running_e.png' alt='During the test' width='1640' height='1356' loading='lazy'></figure><ol><li>Status bar — Shows \"Running\"</li><li>Live data — Shows current, voltage, speed, and temperature</li><li>\"KV\" — Shows the value of the current speed divided by the motor voltage</li><li>Chart — Shows the trends of current and speed</li><li>\"Stop\" — Ends early</li></ol><p><b>Notes</b></p><ul><li>These settings are independent of those on the break-in page.</li><li>Before going from reverse to forward, press \"Stop\" once first.</li><li>The 4.0 V voltage limit is there to protect the motor; do not attempt to bypass it.</li><li>Pressing \"Start\" begins the test immediately. With \"Time limit only\" selected, the test runs for the full set time; with \"Smart stable\" selected, it may end before the time is up.</li></ul>"
            )},
            {"id": "records", "t": "10. History", "html": (
                "<div class='manual-note'>Automatically saves the complete data of every break-in; up to 50 records.</div><h3>Record List</h3><figure><img src='/images/manual-10-records_e.png' alt='History' width='1640' height='2652' loading='lazy'></figure><ol><li>Count — Shows how many records are currently stored</li><li>\"Manage\" — Set what happens when the capacity is full; clear all</li><li>\"Import Record\" — Imports a previously exported file</li><li>A record — Shows the name, time, duration, mode, end reason, and summary</li><li>\"View\" — Shows the data of each stage</li><li>\"Apply\" — Applies the recipe of this record back to the break-in page</li><li>\"Export\" — Downloads it as a file</li><li>\"Delete\" — Removes this record (cannot be undone)</li></ol><h3>Record Details</h3><figure><img src='/images/manual-10-records-detail_e.png' alt='Record details' width='1640' height='2326' loading='lazy'></figure><ol><li>Record name — Shows which record it is</li><li>\"Edit Name\" — Changes the name of this record</li><li>\"Summary\" — Shows the result of the whole session</li><li>\"Stage Detail\" — Shows the data of each stage of each pass</li><li>Settings — Shows the values that are restored when the record is applied</li><li>\"Apply to Break-in Page\" — Applies the recipe back to the break-in page</li><li>\"Export This Record\" — Downloads it as a file</li><li>\"Delete This Record\" — Removes this record</li><li>\"Share to Global Database\" — Uploads it for other users (see Section 11)</li></ol><h3>Apply</h3><figure><img src='/images/manual-10-records-apply_e.png' alt='Apply confirmation' width='1640' height='592' loading='lazy'></figure><ol><li>Prompt — The current settings of the break-in page will be overwritten</li><li>Confirm — Press it to apply and jump to the break-in page</li></ol><h3>Export</h3><figure><img src='/images/manual-10-records-export_e.png' alt='Export format' width='1640' height='592' loading='lazy'></figure><ol><li>Description — JSON can be imported again; CSV can be opened in a spreadsheet</li><li>Format — Select \"CSV\" or \"JSON\"</li></ol><h3>Manage</h3><figure><img src='/images/manual-10-records-manage_e.png' alt='Record management' width='1640' height='816' loading='lazy'></figure><ol><li>\"Stored:\" — Shows the number of records</li><li>\"Flash Usage:\" — Shows the storage space (not updated while running; updated after stopping)</li><li>\"Auto-overwrite oldest when full\" — Checked by default; at 50 records the oldest is deleted automatically</li><li>\"Clear All Records\" — Deletes all records (cannot be undone)</li></ol><h3>Import</h3><figure><img src='/images/manual-10-records-import_e.png' alt='Import record' width='1640' height='710' loading='lazy'></figure><ol><li>Choose file — Select a previously exported JSON</li><li>\"Start Import\" — Imports this record</li></ol><p><b>Notes</b></p><ul><li>The average speed and stable current in the summary are the figures of the last stage that has values; the maximum temperature is the peak of the whole session.</li><li>\"≈\" before \"Avg RPM\" indicates that the speed of that stage did not reach the stability criterion.</li><li>Import accepts JSON only; importing the same record again overwrites it; files whose content has been altered or that do not come from the same batch of machines are rejected.</li><li>The export file name is <code>motorlab_&lt;date&gt;_&lt;time&gt;_&lt;model&gt;[_&lt;note&gt;]</code>.</li><li>After \"Auto-overwrite oldest when full\" is unchecked, break-in cannot be started once 50 records are stored; free up space first.</li><li>Neither a software update nor a WiFi reset clears the records.</li></ul>"
            )},
            {"id": "database", "t": "11. Global Database", "html": (
                "<div class='manual-note'>Share break-in records with users worldwide; the machine connects to the internet directly to do so. A WiFi network with internet access is required (available on both M1 and Pro).</div><h3>Browse and Download</h3><figure><img src='/images/manual-11-share_e.png' alt='Global Database' width='1640' height='1726' loading='lazy'></figure><ol><li>\"Motor Model\" — Filter by model</li><li>\"Country\" — Filter by country</li><li>\"Completion\" — Filter by whether the break-in completed</li><li>Mode — Filter by break-in mode</li><li>\"Sort\" — Select the sort order</li><li>\"Per Page\" — Select 10, 50, or 100 records per page</li><li>\"Refresh (fetch latest)\" — Goes online to fetch the latest 100 records</li><li>List — Shows the model, sharer, country, speed, stable value, and date of each record</li><li>\"Download\" — Saves it to \"History\" on this machine</li><li>\"Apply\" — Saves it and applies the recipe to the break-in page</li><li>Paging — Press \"Prev\" or \"Next\"</li></ol><h3>Share Your Own Records</h3><figure><img src='/images/manual-11-share-upload_e.png' alt='Share confirmation' width='1640' height='882' loading='lazy'></figure><ol><li>Public content — Confirm the fields that will be made public (model, note, sharer, country, complete data)</li><li>Confirm — Press it to upload</li></ol><p><b>Notes</b></p><ul><li>Sharing starts from the record details under \"History\", by pressing \"Share to Global Database\".</li><li>Uploading constitutes consent to publication; to have a record removed, email <b>motorlab.tw@gmail.com</b>.</li><li>Downloaded records are verified.</li><li>When the machine is connected to a WiFi network without internet access, a message indicates that the server cannot be reached.</li></ul>"
            )},
            {"id": "health", "t": "12. AI Motor Health (Pro)", "html": (
                "<div class='manual-note'>Creates a health fingerprint for each motor; retest periodically afterward to see the change since the fingerprint. A motor is compared against itself, not against other motors.<br><b>Measurement error: ±5%</b></div><h3>Motor List</h3><figure><img src='/images/manual-12-health_e.png' alt='Motor list' width='1640' height='812' loading='lazy'></figure><ol><li>\"+ Add Motor\" — Creates a health fingerprint for a motor</li><li>Motor card — Tap the card to view the details</li><li>\"Full Check\" — Compares magnetism, internal loss, and brush contact</li><li>\"Quick Check\" — Compares internal loss only</li><li>\"Rename\" — Changes the name of this motor</li><li>\"Delete\" — Removes this motor</li></ol><h3>Add a Motor</h3><figure><img src='/images/manual-12-health-create_e.png' alt='Add motor' width='1640' height='638' loading='lazy'></figure><ol><li>\"Motor Model\" — Select the model of this motor (required)</li><li>\"Note\" — Enter text for identification (optional)</li><li>\"Build Fingerprint\" — Press it; the fingerprint is built automatically, in about 7–8 minutes</li></ol><h3>During a Check</h3><figure><img src='/images/manual-12-health-progress_e.png' alt='During a check' width='1640' height='570' loading='lazy'></figure><ol><li>Status — Shows \"Collecting data\"</li><li>Progress bar — Shows the current progress</li><li>\"Force Abort\" — Ends early</li></ol><h3>Check Result</h3><figure><img src='/images/manual-12-health-result_e.png' alt='Check result' width='1640' height='1816' loading='lazy'></figure><ol><li>Comparison target — Shows which run this check is compared against</li><li>Result table — Shows \"Previous\", \"This time\", and \"Change\" for each item</li><li>\"OK\" — Closes the result</li></ol><h3>Motor Details</h3><figure><img src='/images/manual-12-health-detail_e.png' alt='Motor details' width='1640' height='1078' loading='lazy'></figure><ol><li>Motor name — Shows which motor it is</li><li>\"Health Fingerprint\" — Shows the values at the time the fingerprint was created</li><li>\"Change Since Fingerprint\" — Shows \"Current\", \"vs Fingerprint\", \"Measurement Error Band\", and \"Position\" for each item</li></ol><figure><img src='/images/manual-12-health-trend_e.png' alt='Trend and check history' width='1640' height='2690' loading='lazy'></figure><ol><li>\"Measurement Trend\" — The starting point is the run in which the fingerprint was created; each item takes it as 100%</li><li>\"How to read this chart\" — Explains how to interpret the chart</li><li>\"Check History\" — Shows the values of each check</li></ol><table class='manual-table'><thead><tr><th>Position</th><th>Meaning</th></tr></thead><tbody><tr><td>inside</td><td>Within the measurement error band; does not mean the motor has changed</td></tr><tr><td>outside</td><td>Beyond the measurement error band</td></tr><tr><td>outside ↑loss / outside ↓loss</td><td>Beyond the band, with an indication that the loss has increased or decreased</td></tr></tbody></table><p><b>Notes</b></p><ul><li>Complete the break-in of the motor before creating the fingerprint; the fingerprint represents the best condition of this motor.</li><li>When \"This motor has an old-format fingerprint. Please rebuild the fingerprint before checking.\" appears, rebuild the fingerprint once as prompted.</li><li>The system only presents values and changes; it does not score, and it does not judge whether the motor should be replaced.</li><li>Treat a change as real only when two consecutive checks both fall outside the band.</li><li>Only current and speed rising together is what a contact surface growing with wear looks like; one of them moving alone does not count.</li><li>Rebuild the fingerprint after washing the motor or after deep maintenance.</li><li>Up to 50 history entries per motor, and up to 20 motors per machine.</li><li>During a check, do not cut power and do not press other buttons; overheating aborts it automatically.</li><li>Compare internal-loss and brush-related values at similar temperatures whenever possible.</li></ul>"
            )},
            {"id": "bearing", "t": "13. Bearing Resistance Test", "html": (
                "<div class='manual-note'>Measures bearing smoothness; available on any edition. The longer the full-stop time, the smoother the bearing.<br><b>Measurement error: ±10%</b></div><h3>Start a Test</h3><figure><img src='/images/manual-13-bearing_e.png' alt='Bearing Resistance Test' width='1640' height='736' loading='lazy'></figure><ol><li>\"Test Voltage\" — Select 2.4 V or 3.0 V</li><li>\"Start Test\" — Press it; the entire process is automatic</li></ol><h3>During the Test</h3><figure><img src='/images/manual-13-bearing-progress_e.png' alt='During the test' width='1640' height='928' loading='lazy'></figure><ol><li>\"Phase\" — Shows the current step</li><li>\"Current RPM\" — Shows the live speed</li><li>Progress bar — Shows the current progress</li></ol><h3>Read the Results</h3><figure><img src='/images/manual-13-bearing-result_e.png' alt='Test result' width='1640' height='946' loading='lazy'></figure><ol><li>\"Start RPM\" — The speed before power is cut</li><li>\"Full-stop Time\" — The seconds from power cut to standstill</li><li>\"Measured temp.\" — For cross-checking</li></ol><p><b>Notes</b></p><ul><li>Measurement requires a properly working RPM sensor.</li><li>Only the time is shown; compare the times of the same motor at different periods, or of different motors, with each other.</li><li>Testing 2–3 times to check repeatability is recommended.</li></ul>"
            )},
            {"id": "brush", "t": "14. Brush Contact Stability Test", "html": (
                "<div class='manual-note'>Shows how stable the contact between the brushes and the commutator is; available on any edition. The steadier the waveform = the more stable the contact.<br><b>Relative comparison tool; no absolute error is specified.</b></div><h3>Start a Test</h3><figure><img src='/images/manual-14-brush_e.png' alt='Brush Contact Stability Test' width='1640' height='650' loading='lazy'></figure><ol><li>\"Start Test\" — Press it; the entire process is automatic</li></ol><h3>During the Test</h3><figure><img src='/images/manual-14-brush-progress_e.png' alt='During the test' width='1640' height='820' loading='lazy'></figure><ol><li>Status — Shows \"Collecting data\"</li><li>Progress bar — Shows the current progress</li></ol><h3>Read the Results</h3><figure><img src='/images/manual-14-brush-result_e.png' alt='Test result' width='1640' height='1324' loading='lazy'></figure><ol><li>Dot chart — The smoother = the more stable the contact</li><li>\"Smoothing\" — Drag to adjust how much the curve is smoothed (1–10)</li><li>\"Raw cloud\" — Check it to show the distribution of the raw data</li><li>Measurement temperature — For cross-checking</li><li>\"OK\" — Closes the result</li></ol><p><b>Notes</b></p><ul><li>Compare the same motor at different periods, or different units of the same model; do not look at the absolute values.</li><li>After \"OK\" is pressed, the chart of this run is cleared; take a screenshot first if you need to keep it.</li></ul>"
            )},
            {"id": "tamiya", "t": "15. Tamiya Motor Specs", "html": (
                "<div class='manual-note'>Built-in quick-reference table of the official specifications of 15 Tamiya Mini 4WD® motors.</div><figure><img src='/images/manual-15-tamiya_e.png' alt='Tamiya Motor Specs' width='1640' height='1460' loading='lazy'></figure><ol><li>Mini 4WD PRO Series (double shaft) — 6 models</li><li>Mini 4WD Standard Series (single shaft) — 9 models</li></ol><p><b>Notes</b></p><ul><li>The listed values are the figures officially published by Tamiya under the recommended load; the latest specifications published by Tamiya prevail.</li><li>Ultra-Dash and Plasma-Dash are prohibited in official races.</li><li>This product has no affiliation with Tamiya Inc. (TAMIYA), and is not authorized, sponsored, or endorsed by it.</li></ul>"
            )},
            {"id": "settings", "t": "16. Settings", "html": (
                "<div class='manual-note'>The settings of the machine. While the system is running, only \"Home\" can be pressed on this page.</div><h3>Language, Motor and Chassis, User, WiFi</h3><figure><img src='/images/manual-16-settings-1_e.png' alt='Settings (1)' width='1640' height='2090' loading='lazy'></figure><ol><li>\"Language\" — Select a language and press \"Confirm\"; the system restarts, in about 10 s</li><li>\"Motor and Chassis\" — Select the motor model and the chassis of the actual car; shared by the whole machine</li><li>\"User Settings\" — Enter a name and country; written to every record</li><li>\"WiFi Settings\" — Change the hotspot name and password; reconnect after saving</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Language</td><td>中文（繁體） / English / 日本語</td><td>中文（繁體）</td></tr><tr><td>Motor Model</td><td>15 Tamiya models</td><td>Hyper-Dash PRO</td></tr><tr><td>Chassis</td><td>21 Tamiya chassis, listed according to the shaft type of the model</td><td></td></tr><tr><td>Name / Country</td><td>Up to 32 characters each</td><td><code>--</code></td></tr><tr><td>SSID Name</td><td>1–32 characters</td><td>MotorTester</td></tr><tr><td>Password</td><td>8–32 characters</td><td>12345678</td></tr></tbody></table><h3>Temperature, Average RPM, and Calibration</h3><figure><img src='/images/manual-16-settings-2_e.png' alt='Settings (2)' width='1640' height='3084' loading='lazy'></figure><ol><li>\"Temperature Calibration\" — Enter a compensation value when the displayed temperature deviates from the actual temperature</li><li>\"Overheat Lock\" — Set the overheat lock temperature</li><li>\"Average RPM Settings\" — Select the tolerance</li><li>\"Module Calibration\" — Run it after removing the motor (see below)</li><li>\"Terminal Voltage Calibration\" — Calibrate the output voltage with a multimeter (see below)</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th><th>Default</th></tr></thead><tbody><tr><td>Cal Offset</td><td>−20 to +20 °C</td><td>0</td></tr><tr><td>Lock Temperature</td><td>25–60 °C</td><td>50</td></tr><tr><td>Tolerance</td><td>120–600 RPM</td><td>240</td></tr></tbody></table><h3>Module Calibration</h3><figure><img src='/images/manual-art-16-modcal.png' alt='Removing the motor' width='1640' height='520' loading='lazy'></figure><ol><li>Motor — Remove it from the fixture</li><li>Machine — Connect nothing to the terminals</li></ol><figure><img src='/images/manual-16-modcal-confirm_e.png' alt='Module Calibration confirmation' width='1640' height='508' loading='lazy'></figure><ol><li>Prompt — Confirm that the motor has been removed</li><li>Confirm — Press it; the machine runs on its own for about 3 minutes and shows \"Calibration complete, applied automatically\" when finished</li></ol><h3>Terminal Voltage Calibration</h3><figure><img src='/images/manual-art-16-termv.png' alt='Multimeter measurement diagram' width='1640' height='520' loading='lazy'></figure><ol><li>Machine — No motor mounted on the terminals</li><li>Motor terminals — The measurement point</li><li>Multimeter — Measure DC voltage</li></ol><figure><img src='/images/manual-16-termv_e.png' alt='Terminal Voltage Calibration' width='1640' height='1030' loading='lazy'></figure><ol><li>Voltage — Select 1–4 V</li><li>Direction — Select forward or reverse</li><li>\"Start (10 s output)\" — Press it; the system outputs for 10 s</li><li>\"Remaining\" — Shows how many seconds remain</li><li>Table — Enter the multimeter readings in the corresponding cells (8 cells in total)</li><li>\"Save\" — Press it after all 8 cells are filled in</li><li>\"Restore Default\" — Returns to the uncalibrated state</li></ol><h3>Upgrade, Update, Verification, and Others</h3><figure><img src='/images/manual-16-settings-3_e.png' alt='Settings (3)' width='1640' height='1932' loading='lazy'></figure><ol><li>\"Version Upgrade\" — Shows the license status; on the M1 edition, a license can be obtained here</li><li>\"Software Update\" — Shows the current version; press \"Check for Updates\" to get a new version</li><li>\"Authenticity Check\" — Shows the \"Device ID\", which can be verified on the official website</li><li>\"RGB Status Light Scenarios\" — Press \"Configure\" to enter the light settings</li><li>\"Engineering Mode\" — For technicians only</li></ol><h3>Get a License (M1 to Pro Upgrade)</h3><figure><img src='/images/manual-16-upgrade-m1_e.png' alt='Version Upgrade on the M1 edition' width='1640' height='534' loading='lazy'></figure><ol><li>\"Device ID\" — The identifier of this machine</li><li>\"Get License\" — Press it, then select a WiFi network to go online (when a previously connected WiFi network is in range, it connects automatically and no selection is needed)</li></ol><figure><img src='/images/manual-16-wifi-login_e.png' alt='Select WiFi' width='1640' height='1550' loading='lazy'></figure><ol><li>WiFi list — Select your home WiFi and enter the password</li><li>\"Rescan\" — Scans again when the network is not found</li><li>\"Back\" — Returns to \"Settings\"</li></ol><figure><img src='/images/manual-16-license_e.png' alt='Scan the code to check out' width='1640' height='2080' loading='lazy'></figure><ol><li>QR Code — Scan it with another device that has internet access to check out</li><li>\"License Detection Status\" — Unlocks automatically after successful payment; maximum wait 10 minutes</li></ol><h3>Software Update</h3><ol><li>Under \"Software Update\", press \"Check for Updates\"</li><li>Select a WiFi network to go online (same screen as the WiFi selection above; when a previously connected WiFi network is in range, it connects automatically)</li><li>When a new version is available, it is downloaded automatically and the machine restarts; the page reloads automatically</li></ol><h3>WiFi List</h3><figure><img src='/images/manual-16-settings-4_e.png' alt='Settings (4)' width='1640' height='970' loading='lazy'></figure><ol><li>Remembered WiFi networks — Up to 8; \"Change password\" can be pressed for each</li><li>\"Add WiFi\" — Stores a WiFi network in advance</li><li>\"Clear WiFi List\" — Use it before transferring the machine to another owner; does not affect the Pro license</li><li>\"Home\" — Returns to the Home page</li></ol><figure><img src='/images/manual-16-wifi-add_e.png' alt='Add WiFi' width='1640' height='1912' loading='lazy'></figure><ol><li>Scanned WiFi networks — Tap the one to be saved</li><li>SSID — Can also be entered manually (including hidden networks)</li><li>Password — Enter the password of this WiFi network</li><li>\"Save\" — Saves it to the list</li></ol><h3>RGB Status Light</h3><figure><img src='/images/manual-16-rgb_e.png' alt='RGB status light settings' width='1640' height='4222' loading='lazy'></figure><ol><li>\"Output Location\" — Select \"Panel\", \"Panel + Built-in\", or \"Built-in\"</li><li>\"Brightness\" — Drag the slider</li><li>\"Preview\" — Tries it for 5 s without saving</li><li>\"Apply\" — Saves</li><li>\"State\" — Select the system state that this slot corresponds to</li><li>\"Mode\" — Select \"Solid\", \"Blink\", or \"Breathing\"</li></ol><table class='manual-table'><thead><tr><th>Field</th><th>Range</th></tr></thead><tbody><tr><td>Brightness</td><td>0–100%</td></tr><tr><td>State</td><td>None / Idle / Running / Cooling / Overheat Stop / Paused</td></tr><tr><td>Mode</td><td>Solid / Blink / Breathing</td></tr><tr><td>Slots</td><td>5 slots, matched from top to bottom</td></tr></tbody></table><p><b>Notes</b></p><ul><li>When the current temperature is 5 °C or more above the overheat lock temperature for 10 s, or the temperature sensor raises an alarm, the machine enters overheat lock, which must be released by pressing \"Reset\".</li><li>When the model and the chassis shaft type do not match, none of \"AI Smart Break-in (beta)\", \"Motor Break-in\", and \"Motor Test\" can be started.</li><li>Module Calibration aborts automatically if you forget to remove the motor.</li><li>In Terminal Voltage Calibration, saving is rejected while a motor or load is connected.</li><li>Do not turn off the power or close the browser during an update; if power is lost partway, the machine automatically returns to the old version.</li><li>After a refund, the machine automatically reverts to M1 when it goes online.</li><li>If you forget the hotspot password, see 18. WiFi Reset.</li></ul>"
            )},
            {"id": "safety", "t": "17. Safety and Protection", "html": (
                "<h3>Automatic Protections While Running</h3><p>The machine monitors automatically throughout any process that drives the motor; on an abnormality it stops immediately and displays the \"Motor stopped\" dialog.</p><figure><img src='/images/manual-17-fault_e.png' alt='&quot;Motor stopped&quot; dialog' width='1640' height='466' loading='lazy'></figure><ol><li>Title — Shows \"Motor stopped\"</li><li>Message — States the cause of the stop and the corrective action</li><li>\"OK\" — Press to close the dialog</li></ol><table class='manual-table'><thead><tr><th>Protection</th><th>Trigger condition</th><th>Response</th></tr></thead><tbody><tr><td>No motor detected</td><td>Powered but no motor current (motor not installed or wiring loose)</td><td>Stops within 3 s</td></tr><tr><td>Motor stalled</td><td>High current but no rotation</td><td>Stops within 5 s</td></tr><tr><td>No RPM signal</td><td>Motor current present but the speed remains 0 (motor not on the fixture or sensor fault)</td><td>Stops within 4 s</td></tr><tr><td>Output short circuit</td><td>Output terminals nearly short-circuited</td><td>Emergency stop (within 0.15 s)</td></tr><tr><td>Overheat</td><td>The temperature sensor raises an alarm, or the current temperature is 5 °C or more above the overheat lock temperature for 10 s</td><td>Stops and locks; must be released by pressing \"Reset\"</td></tr></tbody></table><ul><li>When any of the first four is triggered, the buzzer sounds 4 long beeps, and after the problem is cleared the machine can be restarted directly; overheat gives 5 short beeps and must be released by pressing \"Reset\" (see the table below).</li><li>When the power supply is insufficient, a warning appears at the top of the screen, and the set voltage may not be reached.</li></ul><figure><img src='/images/manual-17-banners_e.png' alt='The two warnings at the top' width='1640' height='442' loading='lazy'></figure><ol><li>\"AP password is still default\" banner — Tap it to open \"Settings\" and change the password</li><li>Insufficient power supply warning — Replace with a power supply that meets the specification</li></ol><h3>Machine-Level Protection Mechanisms</h3><table class='manual-table'><thead><tr><th>Mechanism</th><th>Behavior</th></tr></thead><tbody><tr><td>Overheat protection</td><td>Stops the motor immediately, beeps 5 times, and locks; after the temperature drops back, \"Reset\" must be pressed to release the lock, and pressing \"Reset\" while the temperature is still high locks again. During the lock, only \"Motor Break-in\" and \"Motor Test\" can be entered from the Home page, and only \"Reset\" and \"Home\" can be pressed on the operation pages</td></tr><tr><td>Soft start / soft stop</td><td>The voltage is raised gradually over 5 s on start and lowered gradually over 3 s on stop</td></tr><tr><td>Current limit</td><td>Measurement limit 4 A; above it the reading is capped (the machine does not stop; prolonged high current may trigger overheat protection)</td></tr><tr><td>Boot protection</td><td>Automatically switches back to the previous version when a new version fails to boot repeatedly</td></tr><tr><td>Main-program unresponsive protection</td><td>Automatically cuts off the motor output and displays a notice; the machine can be started again directly. If the program remains unresponsive, the machine restarts automatically and shows a notice once after reconnection</td></tr></tbody></table><figure><img src='/images/manual-17-overheat_e.png' alt='Screen during overheat lock' width='1640' height='1402' loading='lazy'></figure><ol><li>\"Overheat lock\" — Status tag at the upper right</li><li>Status bar — Shows \"Overheat stop — press Reset to clear\"</li><li>\"Reset\" — Press after the temperature has dropped back to release the lock</li></ol><div class='manual-note'><b>Power Supply Safety (Mandatory)</b><br>This machine must be powered by a safety-certified power supply rated <b>5 V DC / 6 A or higher</b>.<br><b>Using a power supply that does not meet the specification (excessive voltage, poor quality, no safety certification, etc.) will damage the machine and creates a fire hazard.</b><br><b>Machine faults or damage caused by using a power supply that does not meet the specification are not covered by the warranty.</b><br>Do not use power supplies of unknown origin or modified power supplies.</div>"
            )},
            {"id": "wifireset", "t": "18. WiFi Reset (Recovery)", "html": (
                "<div class='manual-note'>When the hotspot name or password is forgotten, reset the hotspot to <code>MotorTester</code> / <code>12345678</code>.</div><figure><img src='/images/manual-art-18-wifireset.png' alt='WiFi reset diagram' width='1640' height='480' loading='lazy'></figure><ol><li>RESET button on the machine — Press and hold for 5 s</li><li>Buzzer — Beeps 10 times</li><li>Machine — Restarts automatically</li><li>Phone, tablet, or computer — Reconnect using the default name and password</li></ol><p>Only the hotspot name and password are reset; the break-in parameters, all calibrations and settings, the Pro license, the history records, the health fingerprints, the RGB settings, and the remembered WiFi networks are all retained.</p>"
            )},
            {"id": "faq", "t": "19. Frequently Asked Questions", "html": (
                "<p><b>Q: After the update, the motor rotates in the opposite direction from before?</b><br>A: Since v3.10.1 the direction labeling has been corrected; forward on the screen is now the forward rotation of the motor. Correct any direction markings on fixtures, stickers, or notes accordingly.</p><p><b>Q: The health check shows \"This magnet reading is not trustworthy\", but this motor is new?</b><br>A: Clean the commutator and brushes first, then test again. <b>Do not spray oil into the motor</b>; oil creeping onto the commutator distorts all electrical measurements.</p><p><b>Q: Why does AI Smart Break-in run longer than before?</b><br>A: A single session now stops only after the motor has been broken in to its best condition. Most motors take about 1.5–2 hours; leaving the time limit at 3h is recommended.</p><p><b>Q: \"Start\" of AI Smart Break-in is gray?</b><br>A: There are three cases, and the screen states the reason in each: a model that is not yet supported is selected; the model and the chassis shaft type do not match; the machine is running or in overheat lock.</p><p><b>Q: In the torque prediction chart my line is below the standard line. Is the motor broken?</b><br>A: Not necessarily. Unit-to-unit variation within the same model is inherently large, and a line slightly below the standard line is very common.</p><table class='manual-table'><thead><tr><th>Problem</th><th>Action</th></tr></thead><tbody><tr><td>No beep at power-on</td><td>Confirm that the power supply is 5 V</td></tr><tr><td>Connected, but the web page does not open</td><td>Confirm that the URL begins with <code>http://</code>; turn off mobile data; refresh</td></tr><tr><td>\"Action timed out. Please retry\" appears</td><td>Mostly caused by unstable WiFi; refresh the web page and try again</td></tr><tr><td>The device disconnects during a long break-in</td><td>Reconnect to the machine's WiFi and refresh; break-in continues on the machine</td></tr><tr><td>Forgot the hotspot password</td><td>See 18. WiFi Reset</td></tr><tr><td>4 long beeps and automatic stop</td><td>Clear the cause shown on the screen, then restart directly</td></tr><tr><td>\"The controller stopped responding briefly; motor output was cut off automatically\" or \"Device restarted automatically\" appears</td><td>This is a protective action, not a problem with the motor; after pressing OK the machine can be started again directly. If it happens repeatedly, unplug the power and power on again</td></tr><tr><td>Stops automatically a few seconds after starting</td><td>Check the cause on the screen: motor not connected properly, stalled, or short-circuited; also check the power supply</td></tr><tr><td>The motor is turning but the speed shows 0</td><td>Check the alignment of the reflector disc and the fixture; avoid strong light shining directly on the sensing area</td></tr><tr><td>Overheat lock cannot be released</td><td>Wait for the temperature to drop, then press \"Reset\"</td></tr><tr><td>A Speed Mode stage is marked \"Not reached\"</td><td>Lower the target speed; check the fixture and the sensor</td></tr><tr><td>Is one AI Smart Break-in session enough?</td><td>Yes; once break-in complete is shown, the motor is ready to race</td></tr><tr><td>Should a motor with unknown break-in history be broken in first?</td><td>Using AI Smart Break-in directly is recommended; a motor that is already broken in finishes quickly</td></tr><tr><td>Characterization takes several minutes. Is that normal?</td><td>Yes; the full run takes about 6–7 minutes</td></tr><tr><td>The 3-pass consistency value is large</td><td>Check that the motor is clamped firmly, then retest; brand-new motors are inherently larger</td></tr><tr><td>Which motors are supported?</td><td>Tamiya Mini 4WD® 130-size motors (single shaft, double shaft)</td></tr><tr><td>What are the requirements for the power supply?</td><td>5 V DC / 6 A or higher, safety-certified; when the supply is insufficient, a warning appears in the interface, commonly with cables that are too thin or low-wattage power supplies. <b>A power supply that does not meet the specification will damage the machine and poses a fire risk, and is not covered by the warranty</b> (see Section 17)</td></tr><tr><td>Getting a license is stuck at connecting</td><td>Re-enter the WiFi password, or switch to a WiFi network with internet access</td></tr><tr><td>After a Pro refund</td><td>The machine automatically reverts to M1 when it goes online</td></tr><tr><td>The \"AP password is still default\" banner appears</td><td>Change the password in \"WiFi Settings\"</td></tr><tr><td>Is measurement data uploaded?</td><td>No; only the records you actively share go into the global database</td></tr><tr><td>What happens when History reaches 50 records?</td><td>By default the oldest record is overwritten automatically (this can be turned off in \"Manage\"); export important records first</td></tr><tr><td>Does a software update erase the records?</td><td>No</td></tr><tr><td>Does a failed update make the machine unusable?</td><td>No; it automatically returns to the previous version</td></tr><tr><td>Can the power be unplugged while idle?</td><td>Yes; wait until the motor has stopped completely, \"Applying\" is not shown on the screen, and no update is in progress</td></tr><tr><td>Cannot start (system busy or overheated) is shown</td><td>Wait for the current process to finish, or press \"Stop\", then operate again</td></tr><tr><td>Cannot start (current sensor fault) is shown</td><td>Power off and on again; if it still appears, contact customer support</td></tr><tr><td>Symbols in a note or name are replaced</td><td><code>\" \\ { } [ ]</code> are automatically replaced with similar symbols</td></tr></tbody></table>"
            )},
            {"id": "physics", "t": "20. Physics Basics", "html": (
                "<div class='manual-note'>Plain-language explanations of the terms encountered in measurement and break-in.</div><table class='manual-table'><thead><tr><th>Term</th><th>Plain-language explanation</th></tr></thead><tbody><tr><td>Steady state</td><td>The state in which the break-in indicators no longer improve, i.e. the motor is broken in</td></tr><tr><td>Optimum break-in point</td><td>The best point to stop, where the improvement has just been used up and wear has not yet begun; different for every motor</td></tr><tr><td>Stop criterion</td><td>The basis on which each break-in stage decides when to move on</td></tr><tr><td>Stage advance</td><td>Break-in moving from one stage into the next</td></tr><tr><td>Stable voltage</td><td>The voltage actually delivered to the motor at the moment the stage is judged stable</td></tr><tr><td>Stable tolerance</td><td>The range of fluctuation allowed for judging the motor stable enough; the smaller, the stricter the check</td></tr><tr><td>Breakaway voltage</td><td>The minimum voltage required for the motor to start rotating from rest; the lower, the smoother</td></tr><tr><td>Commutation sparking</td><td>The tiny arcs produced as the brushes switch the current on the commutator; the smoother the contact surface, the smaller the sparks</td></tr><tr><td>Demagnetization</td><td>Irreversible weakening of the magnets; stop once the optimum break-in point is reached, since further break-in only consumes service life</td></tr><tr><td>False conduction</td><td>An artifact of especially good-looking values caused by conductive break-in oil; not genuine break-in</td></tr><tr><td>KV value</td><td>Current speed ÷ motor voltage (rpm/V)</td></tr><tr><td>Motor internal loss</td><td>The electricity the motor itself consumes when running with no load; lower is better, but not without limit</td></tr><tr><td>Torque prediction chart</td><td>Plots the estimated torque of this motor and the official standard on the same chart</td></tr><tr><td>I0 (no-load current)</td><td>The current when the motor runs with no load; at the same speed, the lower, the smoother</td></tr><tr><td>T_loss (loss torque)</td><td>The torque consumed inside the motor itself; lower is better</td></tr><tr><td>Tc (Coulomb friction)</td><td>The portion of the loss that is independent of speed</td></tr><tr><td>Km (quality factor)</td><td>How much torque the same electrical power yields; comparable across models</td></tr><tr><td>Loss fit R²</td><td>The closer to 1, the more reliable this set of data</td></tr><tr><td>3-pass consistency</td><td>The maximum difference in I0 among the three measurement passes</td></tr><tr><td>Natural drift</td><td>The values of the same motor differ slightly each time it is measured, which is normal; look at the trend rather than comparing single points</td></tr><tr><td>Systematic difference</td><td>An overall offset caused by different machines, fixtures, and power supplies; before/after comparison on the same machine is the most reliable</td></tr><tr><td>Bearing resistance</td><td>The mechanical friction between the shaft and the bearings</td></tr><tr><td>Brush contact stability</td><td>How stable the contact between the brushes and the commutator is</td></tr><tr><td>Ripple</td><td>Small, rapid fluctuations on the current; the steadier it is, the better the brushes are seated</td></tr></tbody></table>"
            )},
            {"id": "leds", "t": "21. Status Light and Sound Signals", "html": (
                "<h3>Status Light (Default Configuration; Can Be Changed in \"RGB Status Light Scenarios\")</h3><figure><img src='/images/manual-art-21-leds.png' alt='Status light diagram' width='1640' height='728' loading='lazy'></figure><ol><li>Overheat lock — Blinking red; press \"Reset\" after cooling down</li><li>Cooling — Breathing green</li><li>Paused — Fast-blinking orange; press \"Resume\" to continue break-in</li><li>Idle — Breathing blue</li><li>Running — Blinking green</li><li>Light off — No matching state, or turned off</li></ol><h3>Sounds (Not Customizable)</h3><figure><img src='/images/manual-art-21-beeps.png' alt='Sound signal diagram' width='1640' height='832' loading='lazy'></figure><ol><li>3 short, 1 long — Power-on complete</li><li>2 beeps — Measurement or test complete</li><li>3 beeps — Break-in complete</li><li>1 long beep — Break-in paused as scheduled, waiting for you to press \"Resume\"</li><li>5 short beeps — Overheat lock</li><li>4 long beeps — Motor fault stop; the cause is shown on the screen at the same time</li><li>10 beeps — WiFi reset triggered, followed by an automatic restart</li></ol><p class='manual-contact'><b>Reporting a Problem</b><br>Please include: the software version (\"Software Update\" under \"Settings\"), the edition (M1 or PRO in the Home page title), a screenshot of the problem, whether the machine was running, and the steps to reproduce. Customer support: <b>motorlab.tw@gmail.com</b></p>"
            )},
        ],
        "ja": [
            {"id": "precautions", "t": "0. ご使用の前に・安全上の注意", "html": (
                "<div class='manual-note'><b>初めてご使用になる前に、本章を必ずお読みください。安全上の注意に従わずに使用したことにより生じた人身傷害、財産の損害、または本機の損傷については、使用者ご自身の責任となり、保証も適用されません。</b></div><h3>電源の安全</h3><ul><li>本機には、<b>DC 5 V／6 A 以上</b>で<b>安全規格の認証を取得した</b>電源装置を使用してください。</li><li><b>仕様に適合しない電源（電圧が高すぎるもの、粗悪品、安全規格の認証がないもの、出所不明のもの、改造品）を使用すると、本機が損傷し、火災を引き起こす危険があります。これにより生じた故障または損害は保証の対象外です。</b></li><li>電源ケーブルまたはコネクターに破損、発熱、異臭がある場合は、使用を続けないでください。</li></ul><h3>運転時の安全（モーターの高速回転）</h3><ul><li><b>モーターの運転中は、手、工具、その他いかなる物でも、シャフト、ギヤ、反射ディスクに絶対に触れないでください</b>——高速回転により、切り傷、巻き込み、飛散によるけがのおそれがあります。</li><li>運転前に、モーターが<b>治具にしっかり固定されている</b>ことを確認してください。固定されていないモーターは、高速回転時に外れて飛ぶおそれがあります。</li><li><b>顔、髪、ゆったりした衣服、装身具</b>を運転中のモーターに近づけないでください。</li><li>モーターと周辺部品は運転後に<b>熱くなります</b>。停止直後に素手で触れないでください。</li><li>運転中に異音、異臭、発煙、火花が生じた場合は、<b>直ちに電源を切り</b>、点検してください。</li></ul><h3>環境の安全</h3><ul><li><b>本機は防水ではありません</b>：使用時も保管時も、<b>水気、湿気、雨を避けてください</b>。液体（水、油、飲料）を本体や回路にかけないでください。</li><li><b>平らで安定し、頑丈で、耐熱性があり、不燃性</b>の台の上に置いてください。じゅうたん、紙、可燃物の上で運転しないでください。</li><li>周囲の<b>通気と放熱</b>を確保し、本体の放熱孔をふさがないでください。密閉された高温の環境で長時間運転しないでください。</li><li>火気、熱源、直射日光を避けてください。</li></ul><h3>操作の安全</h3><ul><li><b>お子様は保護者の監督のもとでご使用ください</b>。部品とモーターには小さな部品や鋭い縁があります。幼児だけで触れさせないでください。</li><li>本機または回路を分解、改造しないでください。指定外のモーターまたは負荷を本機で駆動しないでください。</li><li><b>端子はモーター接続専用です</b>。短絡による損傷を防ぐため、電池、電源、その他の負荷を接続しないでください。</li><li>長時間使用しないときは、<b>電源を抜いてください</b>。</li></ul><h3>測定の再現性（同一の本機、同一のモーター、異なるセッション間）</h3><table class='manual-table'><thead><tr><th>項目</th><th>再現性</th></tr></thead><tbody><tr><td>磁力系</td><td>±5%</td></tr><tr><td>内部損失系</td><td>±3%</td></tr><tr><td>回転数</td><td>±1%</td></tr><tr><td>トルク予測</td><td>±10%</td></tr><tr><td>ベアリングの完全停止時間</td><td>±10%（約 ±0.2 秒）</td></tr><tr><td>ブラシの落点図</td><td>絶対的な規格は設けていません</td></tr></tbody></table><div class='manual-note'><b>変化が上表の範囲を超えていない場合は、まず測定ばらつきとして扱ってください。</b></div><h3>測定データに関する注意</h3><ul><li>本機のデータは、<b>同一の本機における前後の対比と相対比較専用</b>です。機器が異なるとデータに系統的な差があるため、<b>他の人のデータや市販のデータと直接比較しないでください</b>。</li><li>測定時は<b>導電性の慣らしオイル</b>を使用しないでください（読み値が不正確になります。「5. モーター慣らし」を参照）。</li><li><b>温度は測定データに影響します。各測定データは参考値です。</b> 各結果ページには、その回の「測定温度」が表示されます。同じモーターを日または季節をまたいで比較するときは、温度も併せて確認してください。温度差が大きいほど、数値の比較可能性は低くなります。</li></ul><div class='manual-note'>本機は複数の自動保護機能を内蔵していますが（「17. 安全と保護」を参照）、これらは補助であり、<b>使用者による安全な操作と監視の代わりにはなりません</b>。</div>"
            )},
            {"id": "start", "t": "1. クイックスタート", "html": (
                "<div class='manual-note'><b>電源を接続する前に必ず確認してください</b>：本機には、<b>DC 5 V／6 A 以上</b>で安全規格の認証を取得した電源装置を使用してください。<b>仕様に適合しない電源を使用すると、本機が損傷し、さらには火災を引き起こすおそれがあり、保証も適用されません</b>（「0. ご使用の前に」および「17. 安全と保護」を参照）。</div><h3>電源とモーターを接続する</h3><figure><img src='/images/manual-art-01-setup.png' alt='配線の概略図' width='1640' height='680' loading='lazy'></figure><ol><li>電源装置 — 本機に接続すると、インジケーターが点灯し、起動のビープ音が鳴ります</li><li>本機 — 平らで安定した、耐熱性のある台の上に置きます</li><li>モーター — 治具にしっかり固定します</li><li>スマートフォン、タブレット、またはパソコン — 本機の操作に使用します</li></ol><h3>接続して 2 つの初回設定を完了する</h3><ol><li>端末の WiFi を「MotorTester」に接続します（既定のパスワード <code>12345678</code>）</li><li>ブラウザで <code>http://10.10.10.1/</code> を開きます（「2. 接続」を参照）</li><li>「システム設定」の「WiFi 設定」に入り、パスワードを強固なものに変更します。変更しないと、誰でも接続して本機を操作できます（「16. システム設定」を参照）</li><li>「システム設定」の「モジュール校正」に入り、<b>先にモーターを取り外してから</b> 1 回実行します。全自動で約 3 分です（「16. システム設定」を参照）</li></ol>"
            )},
            {"id": "connect", "t": "2. 接続", "html": (
                "<div class='manual-note'>スマートフォン、タブレット、またはパソコンのブラウザで本機を操作します。プログラムのインストールは一切不要です。</div><h3>本機に接続する</h3><figure><img src='/images/manual-art-02-connect.png' alt='接続の概略図' width='1640' height='520' loading='lazy'></figure><ol><li>スマートフォン、タブレット、またはパソコン — WiFi 設定を開きます</li><li>本機の WiFi ホットスポット — 「MotorTester」を選択し、パスワードを入力します</li><li>本機 — ホットスポットにはインターネット接続がありません。端末に「インターネット未接続」と表示された場合は、接続を維持するよう選択します</li><li>ブラウザのアドレスバー — <code>http://10.10.10.1/</code> を入力します（先頭は http です。https ではありません）</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>内容</th></tr></thead><tbody><tr><td>URL</td><td><code>http://10.10.10.1/</code></td></tr><tr><td>ホットスポットの既定の名前／パスワード</td><td><code>MotorTester</code>／<code>12345678</code></td></tr><tr><td>端末</td><td>スマートフォン、タブレット、ノートパソコンのいずれも可</td></tr><tr><td>接続数</td><td>同時に操作できるのは 1 台のみ</td></tr></tbody></table><h3>ショートカットを追加する（毎回 URL を入力する必要がなくなります）</h3><p>先に本機の WiFi に接続して操作画面を開き、端末に応じてショートカットを追加します。以後はアイコンをタップするだけで開けます。</p><figure><img src='/images/manual-art-02-shortcut-phone.png' alt='スマートフォンとタブレットでのショートカット追加' width='1640' height='500' loading='lazy'></figure><ol><li>ブラウザのメニュー — 開きます（iPhone／iPad は Safari の共有ボタン、Android はブラウザのメニュー）</li><li>メニュー内の項目 — 「ホーム画面に追加」を選択します（Android でも同じ名称です）</li><li>ホーム画面のアイコン — 以後はこれをタップして直接開きます</li></ol><figure><img src='/images/manual-art-02-shortcut-pc.png' alt='パソコンでのショートカット追加' width='1640' height='480' loading='lazy'></figure><ol><li>ブラウザのメニュー — 開きます</li><li>メニュー内の項目 — 「ショートカットを作成」または「アプリとしてインストール」を選択します</li><li>デスクトップのアイコン — 以後はこれをクリックして直接開きます</li></ol><p>パソコンでは、アドレスバーの URL をデスクトップにドラッグすることもできます。URL は <code>http://10.10.10.1/</code> として保存してください。</p><h3>単一接続（複数台の切り替え）</h3><figure><img src='/images/manual-art-02-single.png' alt='単一接続の概略図' width='1640' height='560' loading='lazy'></figure><ol><li>先に接続した端末 — 「別の端末に接続が引き継がれました。再接続するにはページを更新してください。」と表示され、画面の更新が止まります</li><li>後から接続した端末 — 自動的に操作側になります</li><li>本機 — 実行中の慣らしまたはテストは、端末の切り替えの影響を受けません</li></ol><p>元の端末に戻すには、その端末でページを更新してください。</p>"
            )},
            {"id": "home", "t": "3. ホーム", "html": (
                "<div class='manual-note'>すべての機能の入口です。タイトルには <code>MotorLab M1</code> または <code>MotorLab PRO</code> が表示されます。</div><figure><img src='/images/manual-03-home_j.png' alt='ホーム' width='1640' height='1052' loading='lazy'></figure><ol><li>タイトル — 現在の版（M1 または PRO）を確認します</li><li>「モーター特性測定」— モーターの特性パラメーターと損失を測定します（4 章を参照）</li><li>「モーター慣らし」— 独自のレシピで慣らしを行います（5 章を参照）</li><li>「モーターテスト」— 単一段階でリアルタイムに観察します（9 章を参照）</li><li>「履歴」— 慣らし記録を表示、適用、エクスポートします（10 章を参照）</li><li>「AI モーター健康管理」— モーターごとの状態変化を追跡します。Pro（12 章を参照）</li><li>「AI トルク予測システム」— 公式標準とトルクを比較します。Pro（8 章を参照）</li><li>「AI スマート慣らし(beta)」— ワンタッチで全自動の慣らしを行います。Pro（6 章を参照）</li><li>「ベアリング抵抗テスト」— ベアリングの滑らかさを測定します（13 章を参照）</li><li>「ブラシ接触安定テスト」— ブラシの接触が安定しているかを確認します（14 章を参照）</li><li>「グローバル慣らしデータ庫」— 他のプレイヤーの記録を閲覧、ダウンロードします（11 章を参照）</li><li>「タミヤモーター仕様」— 公式仕様の早見表（15 章を参照）</li><li>「システム設定」— 本機の各種設定（16 章を参照）</li><li>接続状態 — 「接続済み」と表示されているときのみ操作できます</li></ol><h3>運転中のホーム</h3><figure><img src='/images/manual-03-home-running_j.png' alt='運転中のホーム' width='1640' height='1002' loading='lazy'></figure><ol><li>実行中の機能 — このボタンのみ押せます</li><li>その他の機能 — グレー表示になります。現在の処理が終了するまでお待ちください</li></ol><p><b>注意</b></p><ul><li>M1 版では、3 つの Pro 機能のボタンがグレー表示になり、押すとアップグレードの案内が表示されます。</li></ul>"
            )},
            {"id": "charexp", "t": "4. モーター特性測定", "html": (
                "<div class='manual-note'>モーターの特性パラメーターと損失を全自動で測定し、同型番のモーター同士の比較に使用します。動作は穏やかで、新品の未慣らしモーターにも適しています。<br><b>測定誤差：±5%</b></div><h3>測定を開始する</h3><figure><img src='/images/manual-04-mchar_j.png' alt='モーター特性測定' width='1640' height='982' loading='lazy'></figure><ol><li>方向 — 正転または逆転を選択します（既定は正転）</li><li>「モーター型番」— このモーターの型番を選択します</li><li>「メモ」— 識別用の文字を入力します（任意）</li><li>「測定開始」— 押すと最後まで自動で実行します</li><li>「測定履歴」— 以前の測定結果を表示します</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>方向</td><td>正転／逆転</td><td>正転</td></tr><tr><td>モーター型番</td><td>タミヤ 15 種＋Other</td><td>Hyper-Dash PRO</td></tr><tr><td>メモ</td><td>40 文字以内</td><td>空白</td></tr></tbody></table><h3>測定中</h3><figure><img src='/images/manual-04-mchar-progress_j.png' alt='測定中' width='1640' height='792' loading='lazy'></figure><ol><li>状態 — 「データ収集中」と表示されます。セグメントの間は「次のセグメント準備中…」と表示されます</li><li>プログレスバー — 全体で約 6～7 分です</li><li>「中止」— 測定を途中で終了します</li></ol><h3>結果を見る</h3><figure><img src='/images/manual-04-mchar-result_j.png' alt='測定結果' width='1640' height='1066' loading='lazy'></figure><ol><li>選別のポイント — 同型番のモーター同士の比較では、まず I0 を確認します</li><li>結果表 — 各項目に方向（高いほど良い、低いほど良い、参考、データ品質）が表示されます</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>見方</th></tr></thead><tbody><tr><td>I0（無負荷電流）</td><td>同じ回転数では低いほど良い</td></tr><tr><td>Km（品質係数）</td><td>高いほど良い</td></tr><tr><td>T_loss（損失トルク）</td><td>低いほど良い</td></tr><tr><td>始動電圧</td><td>参考</td></tr><tr><td>損失フィット R²</td><td>1 に近いほど信頼できる</td></tr><tr><td>3 回一致性 (I0)</td><td>数値のみ。判断はご自身で行ってください</td></tr><tr><td>測定温度</td><td>照合用</td></tr></tbody></table><h3>測定記録</h3><figure><img src='/images/manual-04-mrec_j.png' alt='測定記録' width='1640' height='1546' loading='lazy'></figure><ol><li>件数 — 最大 50 件。満杯になると最も古いものを自動削除します</li><li>1 件の記録 — 測定が成功するたびに自動保存されます</li><li>「表示」— この記録の完全な結果を表示します</li><li>「削除」— この記録を削除します</li></ol><figure><img src='/images/manual-04-mrec-detail_j.png' alt='測定記録の詳細' width='1640' height='948' loading='lazy'></figure><ol><li>記録名 — 型番とメモ</li><li>結果表 — 内容は測定完了時と同じです</li></ol><p><b>注意</b></p><ul><li>測定中はモーターに触れないでください。プログレスバーは開始直後から進みます。セグメントの間に一時的に回転が止まるのは正常です。</li><li>慣らし後に同じモーターをもう一度測定して対比すると、最も参考になります。損失系は近い温度で比較してください。</li><li>新品の未慣らしモーターは、3 回一致性の数値がもともと大きめになります。慣らし完了後に再測定すると収束します。</li><li>モーターを取り付けた直後、または冷えた状態からの最初の測定は高めに出ることがあります。2 回目以降の値を基準としてください。</li><li>測定に失敗すると「測定失敗 (起動せず / ロックタイムアウト / 過電流)。再試行してください。」と表示されます。繰り返し失敗する場合は、回転センサーと反射ディスクの位置合わせを確認してください。</li></ul>"
            )},
            {"id": "breakin", "t": "5. モーター慣らし（2 つのモード）", "html": (
                "<div class='manual-note'>低速で長時間運転し、ブラシと整流子を最良の接触状態になじませます。</div><div class='manual-note'><b>慣らし前はベアリングに注油しないでください。</b> 油がブラシまたは整流子に付着すると測定が不正確になり、慣らし時間も大幅に長くなります。注油は慣らし完了後に行ってください。（AI スマート慣らしにも同様に適用されます）</div><table class='manual-table'><thead><tr><th>モード</th><th>対象</th><th>概要</th></tr></thead><tbody><tr><td>電圧モード</td><td>独自のレシピを持つプレイヤー</td><td>各段階を固定電圧で運転</td></tr><tr><td>回転数モード (Beta)</td><td>回転数を基準にしたいプレイヤー</td><td>各段階を設定した回転数に自動制御</td></tr></tbody></table><p>ワンタッチで全自動にしたいプレイヤーは、「AI スマート慣らし(beta)」（Pro、6 章を参照）を使用してください。</p><h3>慣らしページの見方</h3><figure><img src='/images/manual-05-breakin_j.png' alt='モーター慣らしページ' width='1640' height='2506' loading='lazy'></figure><ol><li>ステータスバー — 現在の状態（待機、実行中、冷却中）を確認します</li><li>リアルタイムデータ — 電流、電圧、回転数、KV、温度、および「段階運転時間」の秒数を確認します</li><li>モード — 「電圧モード」または「回転数モード (Beta)」を選択します（運転中は切り替えできません）</li><li>「モーター型番」— このモーターの型番を選択します</li><li>「メモ」— 識別用の文字を入力します（任意）</li><li>「判定基準」— 「時間制限のみ」または「スマート安定」を選択します</li><li>「慣らし回数」— 1～6 回を選択します</li><li>段階表 — 各段階のパラメーターを設定します</li><li>「スタート」— 慣らしを開始します</li><li>「一時停止」— 一時停止後は「再開」に変わります</li><li>「停止」— 今回の慣らしを終了します</li><li>「リセット」— 待機時に前回の表示を消去します</li><li>「ホーム」— ホームに戻ります。慣らしはバックグラウンドで継続します（冷却中および一時停止中は押せません）</li></ol><h3>段階表を設定する（電圧モード）</h3><figure><img src='/images/manual-05-breakin-table_j.png' alt='段階表' width='1640' height='810' loading='lazy'></figure><ol><li>「慣らし回数」— 実行する回数を選択します</li><li>推定合計時間 — 全体の所要時間を確認します</li><li>「電圧V」— この段階の電圧を入力します。0 はスキップです</li><li>「方向」— 正転または逆転を選択します</li><li>「慣らし秒」— この段階の運転秒数を入力します</li><li>「冷却秒」— 段階終了後の冷却秒数を入力します</li><li>「一時停止」— ON を選択すると、この段階の後で停止して操作を待ちます</li><li>「安定許容±mA」— 安定と判定する許容範囲を入力します</li><li>「安定値mA」— この段階の結果を確認します</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>判定基準</td><td>時間制限のみ／スマート安定</td><td></td></tr><tr><td>慣らし回数</td><td>1～6</td><td>1</td></tr><tr><td>電圧V</td><td>0（スキップ）、0.6～4.0</td><td></td></tr><tr><td>方向</td><td>正／逆</td><td></td></tr><tr><td>慣らし秒</td><td>10～600</td><td>10</td></tr><tr><td>冷却秒</td><td>10～600</td><td>10</td></tr><tr><td>一時停止</td><td>ON／OFF</td><td>OFF</td></tr><tr><td>安定許容±mA</td><td>2～50</td><td>50</td></tr></tbody></table><p>入力値が範囲を超えた場合は、自動的に上限または下限に変更され、1 回点滅して知らせます。変更した値は自動的に適用されます。</p><h3>複数回の慣らし</h3><figure><img src='/images/manual-05-breakin-passes_j.png' alt='複数回の慣らし' width='1640' height='1034' loading='lazy'></figure><ol><li>「慣らし回数」— 2 以上を選択します</li><li>タブ — 編集する回を切り替えます</li><li>「この回を以降の全回にコピー」— この回のパラメーターを以降の各回にコピーします</li></ol><h3>回転数モード (Beta)</h3><figure><img src='/images/manual-05-breakin-speed_j.png' alt='回転数モード' width='1640' height='1332' loading='lazy'></figure><ol><li>「回転数モード (Beta)」— 回転数モードに切り替えます</li><li>「判定基準」— 「厳格」「標準」「ゆるめ」のいずれかを選択します</li><li>「回転数rpm」— この段階の目標回転数を入力します。0 はスキップです</li><li>「安定電圧V」— この段階の結果を確認します。目標回転数に到達できない場合は「未達」と表示されます</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th></tr></thead><tbody><tr><td>回転数rpm</td><td>0（スキップ）、6000～30000、1000 刻み</td></tr><tr><td>判定基準</td><td>厳格（より十分に慣らす、時間が長い）／標準／ゆるめ（段階移行が早い）</td></tr></tbody></table><p>方向、時間、回数、コピーの操作は電圧モードと同じです。</p><h3>運転中</h3><figure><img src='/images/manual-05-breakin-running_j.png' alt='運転中' width='1640' height='2448' loading='lazy'></figure><ol><li>ステータスバー — 「実行中」と現在の段階が表示されます</li><li>「現在の段階」— 何回目のどの段階を実行中かを確認します</li><li>「段階運転時間」— この段階の運転済み秒数と合計秒数を確認します</li><li>グラフ — 電流と回転数の推移を確認します</li><li>段階表 — 運転中はロックされ、変更できません</li><li>「一時停止」— ソフトストップ後に一時停止します</li><li>「停止」— ソフトストップ後に終了します。記録にはユーザー中止と記録されます</li></ol><h3>段階間の冷却</h3><figure><img src='/images/manual-05-breakin-cooling_j.png' alt='冷却中' width='1640' height='2442' loading='lazy'></figure><ol><li>ステータスバー — 「冷却中」と表示されます</li><li>「現在の段階」— どの段階の冷却かを確認します</li><li>「停止」— 冷却中でも慣らしを終了できます</li><li>「ホーム」— 冷却中はグレー表示になり押せません。次の段階に入ると元に戻ります</li><li>「一時停止」— 冷却中も押せます</li></ol><h3>一時停止と再開</h3><figure><img src='/images/manual-05-breakin-paused_j.png' alt='一時停止中' width='1640' height='2442' loading='lazy'></figure><ol><li>ステータスバー — 「一時停止中」と表示されます</li><li>「再開」— 中断した位置から継続します。一時停止中はこのボタンのみ押せます</li></ol><h3>段階の一時停止（段階表の「一時停止」列）</h3><figure><img src='/images/manual-05-breakin-hold_j.png' alt='段階の一時停止' width='1640' height='2522' loading='lazy'></figure><ol><li>メッセージ — 本機は長いビープ音を 1 回鳴らして停止し、「設定により第 x 回 段階 c の後で一時停止中。「再開」で次の段階へ進みます」と表示します</li><li>「再開」— モーターの点検後に押すと、続けて次の段階を実行します</li></ol><h3>例：新品モーターの「回ごとに許容差を狭める」慣らし</h3><p>「判定基準」で「スマート安定」を選択し、安定許容差を広い値から狭い値へ、1 回ごとに 1 段ずつ狭めます。</p><table class='manual-table'><thead><tr><th>回</th><th>安定許容±mA</th><th>慣らし秒（上限として使用）</th></tr></thead><tbody><tr><td>1</td><td>50</td><td>60</td></tr><tr><td>2</td><td>30</td><td>90</td></tr><tr><td>3</td><td>20</td><td>120</td></tr><tr><td>4</td><td>10</td><td>180</td></tr><tr><td>5</td><td>5</td><td>240</td></tr></tbody></table><table class='manual-table'><thead><tr><th>表示される状況</th><th>次の操作</th></tr></thead><tbody><tr><td>段階が早めに移行する</td><td>次の回で 1 段狭める</td></tr><tr><td>ほとんどの段階が設定時間いっぱいまで実行される</td><td>次の回も同じ許容差でもう一度実行する</td></tr><tr><td>最小の許容差まで狭めても大半が早めに移行する</td><td>慣らし完了</td></tr><tr><td>同じ許容差で 2 回連続して設定時間いっぱいまで実行される</td><td>ここで終了し、これ以上狭めない</td></tr></tbody></table><div class='manual-note'>各モーターが到達できる安定度は、個体ごとにもともと異なります。これ以上狭められない場合は、慣らしを続けても効果はなく、かえって摩耗が増えます。</div><p>冷却秒は 60 以上を維持し、回と回の間でモーターを確実に冷却してください。</p><p><b>注意</b></p><ul><li>各段階の順序：ソフトスタート → 運転中 → ソフトストップ → 冷却中 → 次の段階。すべて完了するとビープ音が 3 回鳴り、「履歴」に自動保存されます。</li><li>運転中および一時停止中は、すべての設定がロックされます。</li><li>一時停止に時間制限はありません。再開後も、その段階の運転済み秒数は保持されます。</li><li>段階の一時停止の設定と実際の待機秒数は、その回の履歴の記録に書き込まれます。レシピの適用時に併せて適用されます。</li><li>回転数モードでは、各段階の開始から計時開始までに立ち上がり時間があります。目標回転数が高いほど長くなりますが、正常です。</li><li>段階の一時停止は、最後の段階で ON に設定しても機能しません。終了するには、先に再開してから「停止」を押してください。</li><li>慣らしの途中で電源を切らないでください。電源断は中止と同じ扱いになり、一時停止の進行状況も今回のセッションのデータも保持されません。</li><li>高温になると自動的に停止し、記録を保存します。</li><li>「段階運転時間」は、全速運転の秒数のみを積算します。</li></ul><div class='manual-note'><b>「導電性潤滑油」は使用しないでください。</b> 導電性のカーボン粉を含む慣らしオイルを使用すると、回転数が瞬時に上昇し、電圧が瞬時に低下します。これはカーボン粉が一時的に導通することによる見かけ上の現象であり、モーターの慣らしが完了したわけではありません。読み値は不正確になり、実際より良く表示されます。すでに使用した場合は、十分に洗浄してから本機で測定してください。ベアリングへの通常の微量潤滑は影響を受けません。</div>"
            )},
            {"id": "smartbreakin", "t": "6. AI スマート慣らし(beta)（Pro）", "html": (
                "<div class='manual-note'>ワンタッチの全自動慣らし：1 回のセッションでこのモーターの最良の状態まで慣らし、自動的に停止します。</div><h3>スタート</h3><figure><img src='/images/manual-06-ab_j.png' alt='AI スマート慣らし' width='1640' height='1952' loading='lazy'></figure><ol><li>「モーター型番」— このモーターの型番を選択します</li><li>「シャーシ」— 実車のシャーシを選択します。これにより正転・逆転が実車と一致します</li><li>「時間上限」— 「完了まで」、2h、3h、4h のいずれかを選択します</li><li>「スタート」— 押すと全自動で実行します</li><li>「停止」— 途中で終了したいときに押します</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>モーター型番</td><td>15 種（うちカーボンブラシ系 7 種はスタート可能。下記の注意を参照）</td><td></td></tr><tr><td>シャーシ</td><td>型番の軸タイプに応じて表示</td><td></td></tr><tr><td>時間上限</td><td>完了まで／2h／3h／4h</td><td>3h</td></tr></tbody></table><h3>慣らし中</h3><figure><img src='/images/manual-06-ab-running_j.png' alt='慣らし中' width='1640' height='2086' loading='lazy'></figure><ol><li>リアルタイム情報 — 「ラウンド」「動作」「電流変動」「累計回転数」を確認します</li><li>「電流トレンド」— 1 ラウンドにつき 1 点</li><li>「停止」— 直ちに停止します。完了済みのデータは画面に残ります</li></ol><h3>完了</h3><figure><img src='/images/manual-06-ab-done_j.png' alt='完了' width='1640' height='2402' loading='lazy'></figure><ol><li>結果メッセージ — 今回のセッションがどのように終了したかを確認します</li><li>慣らし前後の対比 — 「停止方法」「慣らし前の電流安定度」「慣らし後の電流安定度」を確認します</li><li>「電流トレンド」— セッション全体の推移を確認します</li></ol><table class='manual-table'><thead><tr><th>結果メッセージ</th><th>意味</th></tr></thead><tbody><tr><td>慣らし完了 — このモーターは十分に馴染みました</td><td>正常完了</td></tr><tr><td>時間上限に到達 — 完了未確認。再度開始すると最初から新しいセッションを行います</td><td>時間上限に到達</td></tr><tr><td>手動停止しました</td><td>「停止」を押した</td></tr><tr><td>安全上限で自動停止</td><td>自動保護</td></tr><tr><td>異常停止</td><td>「17. 安全と保護」を参照</td></tr></tbody></table><p><b>注意</b></p><ul><li>現在はカーボンブラシ系 7 種（Hyper-Dash PRO／Mach-Dash PRO／Hyper-Dash 3／Sprint-Dash／Power-Dash／Ultra-Dash／Plasma-Dash）のみに対応しています。その他の 8 種では「この型番はスマート慣らしに未対応です」と表示されます。「モーター慣らし」を使用してください。</li><li>型番とシャーシの軸タイプが合わない場合は、「スタート」がグレー表示になり、「シャーシがモーターの軸タイプと合いません。シャーシを選び直してください」と表示されます。</li><li>「シャーシ」は、「システム設定」の「モーターとシャーシ」と同じ設定です。</li><li>多くのモーターでは約 1.5～2 時間です。</li><li>実行中、モーターの正転と逆転の交互運転、回転数の増減、途中の一時的な回転停止は、いずれも正常です。電源を抜かないでください。</li><li>新品モーターでは、前半の点がまず上向きになるのは正常です。</li><li>グラフとデータは今回のセッションのみを表示します。「リセット」を押すか、新しいセッションをスタートすると消去されます。</li><li>正常完了後、「AI モーター健康管理」で健康指紋を作成するよう案内が表示されます。</li></ul>"
            )},
            {"id": "standardflow", "t": "7. 標準的な慣らしの流れ（慣らし前測定 → 慣らし → 慣らし後測定）", "html": (
                "<div class='manual-note'>慣らしの効果を確認したい場合は、この流れに従ってください。</div><figure><img src='/images/manual-art-07-flow_j.png' alt='標準的な慣らしの流れ' width='1640' height='500' loading='lazy'></figure><h3>ルート A —「AI スマート慣らし(beta)」を使用（Pro）</h3><ol><li>「AI スマート慣らし(beta)」— スタート後、自動停止まで慣らします</li><li>完了画面 — 結果メッセージと慣らし前後の対比を確認します（6 章を参照）</li><li>健康指紋の作成 — 「AI モーター健康管理」でモーターを追加します（12 章を参照）</li></ol><h3>ルート B — M1 版、または自分でパラメーターを設定して慣らす場合</h3><ol start='4'><li>「モーター特性測定」— 慣らし前に 1 回測定します</li><li>「モーター慣らし」— 独自のレシピで慣らしを行います</li><li>「モーター特性測定」— 慣らし後にもう 1 回測定します</li><li>「測定履歴」— 2 件の記録を開いて対比します</li><li>健康指紋の作成 — Pro 版では、慣らし完了後の作成を推奨します（12 章を参照）</li></ol><table class='manual-table'><thead><tr><th>確認する項目</th><th>効果があるときの変化</th></tr></thead><tbody><tr><td>始動電圧</td><td>低下</td></tr><tr><td>Km（品質係数）</td><td>上昇</td></tr><tr><td>I0（無負荷電流）、T_loss（損失トルク）</td><td>上昇も低下もあり得る。単独では判断できない</td></tr></tbody></table><p><b>注意</b></p><ul><li>慣らしの終了直後は、数分待ってから慣らし後測定を行うことを推奨します。</li><li>慣らし後に「AI トルク予測システム」で慣らしの効果を判断しないでください。慣らし後は予測最大トルクが低下するのが一般的です。これは正常であり、モーターが弱くなったことを意味しません。</li><li>きれいな新品モーターは、慣らし後に無負荷電流が上昇することがよくあります。汚れたモーターや長期間放置したモーターでは低下することがあります。どちらも正常です。</li></ul>"
            )},
            {"id": "torque", "t": "8. AI トルク予測システム（Pro）", "html": (
                "<div class='manual-note'>タミヤの公式仕様を基準としてこのモーターのトルクを推算し、公式標準と同じグラフに表示します。<br><b>測定誤差：±10%</b></div><h3>予測を開始する</h3><figure><img src='/images/manual-08-tp_j.png' alt='AI トルク予測システム' width='1640' height='828' loading='lazy'></figure><ol><li>「モーター型番」— このモーターの型番を選択します。型番を誤ると結果は意味を持ちません</li><li>「メモ」— 識別用の文字を入力します（任意）</li><li>「予測開始」— 押すと最後まで自動で実行します。約 90 秒です</li></ol><h3>予測中</h3><figure><img src='/images/manual-08-tp-progress_j.png' alt='予測中' width='1640' height='830' loading='lazy'></figure><ol><li>状態 — 「データ収集中」と表示されます</li><li>プログレスバー — 現在の進行状況を確認します</li><li>「中止」— 途中で終了します</li></ol><h3>結果を見る</h3><figure><img src='/images/manual-08-tp-result_j.png' alt='トルク予測結果' width='1640' height='1986' loading='lazy'></figure><ol><li>「トルク予測グラフ」— 「田宮公式標準」と「この個体」の 2 本の線の高低を比較します</li><li>数値 — 「予測最大トルク」「平均回転数」「定格点トルク」「内部損失」および測定温度を確認します</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>見方</th></tr></thead><tbody><tr><td>トルク予測グラフ</td><td>線が標準線より下＝力が標準より小さい</td></tr><tr><td>予測最大トルク</td><td>数値が大きいほど力が大きい</td></tr><tr><td>平均回転数</td><td>参考</td></tr><tr><td>定格点トルク</td><td>同型番同士の比較用。括弧内は標準値</td></tr><tr><td>内部損失</td><td>低いほど良い</td></tr></tbody></table><p><b>注意</b></p><ul><li>測定が完了しなかった場合は、まずモーターの取り付けと回転センサーの位置合わせを確認してから、再測定してください。</li><li>これは参考値であり、トルク計による実測値ではありません。用途は、異なるモーター同士の比較、または同じモーターの長期的な変化の比較です。</li><li>トルクはモーターが生まれつき持つもので、慣らしでは変えられません。慣らしの効果の判断には使用しないでください。</li><li>同型番でも個体によって数値が異なるのは、正常な個体差です。</li><li>結果に「定格点トルク」と「内部損失」を表示するには、先に「モーター特性測定」を 1 回行ってください（同型番、同メモ）。</li><li>実行中はモーターに触れないでください。高温になると自動的に中止します。</li></ul>"
            )},
            {"id": "test", "t": "9. モーターテスト", "html": (
                "<div class='manual-note'>単一段階でリアルタイムに観察します。記録には書き込みません。<br><b>測定誤差：±1%（回転数）</b></div><h3>設定してスタートする</h3><figure><img src='/images/manual-09-test_j.png' alt='モーターテスト' width='1640' height='1318' loading='lazy'></figure><ol><li>「電圧V」— テスト電圧を入力します</li><li>方向 — 正転または逆転を選択します</li><li>「時間」— 運転秒数を入力します</li><li>「安定許容±」— 安定と判定する許容範囲を入力します</li><li>判定基準 — 「時間制限のみ」または「スマート安定」を選択します</li><li>「スタート」— テストを開始します</li><li>「停止」— テストを終了します</li><li>「リセット」— 前回の表示を消去します</li><li>「ホーム」— ホームに戻ります</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>電圧V</td><td>0.6～4.0</td><td>1.0</td></tr><tr><td>時間</td><td>10～600 秒</td><td>10</td></tr><tr><td>安定許容±</td><td>2～50 mA</td><td>50</td></tr><tr><td>判定基準</td><td>時間制限のみ／スマート安定</td><td>スマート安定</td></tr></tbody></table><h3>テスト中</h3><figure><img src='/images/manual-09-test-running_j.png' alt='テスト中' width='1640' height='1416' loading='lazy'></figure><ol><li>ステータスバー — 「実行中」と表示されます</li><li>リアルタイムデータ — 電流、電圧、回転数、温度を確認します</li><li>「KV」— 現在の回転数をモーター電圧で割った値を確認します</li><li>グラフ — 電流と回転数の推移を確認します</li><li>「停止」— 途中で終了します</li></ol><p><b>注意</b></p><ul><li>この設定と慣らしページの設定は、それぞれ独立しています。</li><li>逆転から続けて正転を行う前に、「停止」を 1 回押してください。</li><li>電圧上限 4.0 V はモーターを保護するためのものです。回避しようとしないでください。</li><li>「スタート」を押すと直ちに開始します。「時間制限のみ」を選択した場合は、設定時間いっぱいまで運転します。「スマート安定」を選択した場合は、設定時間になる前に終了することがあります。</li></ul>"
            )},
            {"id": "records", "t": "10. 履歴", "html": (
                "<div class='manual-note'>慣らしごとの完全なデータを自動保存します。最大 50 件です。</div><h3>記録一覧</h3><figure><img src='/images/manual-10-records_j.png' alt='履歴' width='1640' height='2746' loading='lazy'></figure><ol><li>件数 — 現在の保存件数を確認します</li><li>「管理」— 容量が満杯になったときの動作の設定、全件の消去を行います</li><li>「記録をインポート」— 以前エクスポートしたファイルをインポートします</li><li>1 件の記録 — 名前、日時、所要時間、モード、終了理由、概要が表示されます</li><li>「表示」— 各段階のデータを表示します</li><li>「適用」— この記録のレシピを慣らしページに適用します</li><li>「エクスポート」— ファイルとしてダウンロードします</li><li>「削除」— この記録を削除します（元に戻せません）</li></ol><h3>記録の詳細</h3><figure><img src='/images/manual-10-records-detail_j.png' alt='記録の詳細' width='1640' height='2366' loading='lazy'></figure><ol><li>記録名 — どの記録かを確認します</li><li>「名前を編集」— この記録の名前を変更します</li><li>「概要」— セッション全体の結果を確認します</li><li>「段階の詳細」— 各回の各段階のデータを確認します</li><li>設定パラメーター — 適用時に復元される値を確認します</li><li>「この設定を慣らしページに適用」— レシピを慣らしページに適用します</li><li>「この記録をエクスポート」— ファイルとしてダウンロードします</li><li>「この記録を削除」— この記録を削除します</li><li>「グローバルデータ庫へシェア」— 他のプレイヤーに向けてアップロードします（11 章を参照）</li></ol><h3>適用</h3><figure><img src='/images/manual-10-records-apply_j.png' alt='適用の確認' width='1640' height='596' loading='lazy'></figure><ol><li>メッセージ — 慣らしページの現在の設定は上書きされます</li><li>確認 — 押すと適用し、慣らしページに移動します</li></ol><h3>エクスポート</h3><figure><img src='/images/manual-10-records-export_j.png' alt='エクスポート形式' width='1640' height='596' loading='lazy'></figure><ol><li>説明 — JSON は再インポートでき、CSV は表計算ソフトで開けます</li><li>形式 — 「CSV」または「JSON」を選択します</li></ol><h3>管理</h3><figure><img src='/images/manual-10-records-manage_j.png' alt='記録の管理' width='1640' height='832' loading='lazy'></figure><ol><li>「現在の保存:」— 件数を確認します</li><li>「Flash 使用量:」— 保存領域を確認します（運転中は更新されず、停止後に更新されます）</li><li>「上限到達時に最も古い記録を自動上書き」— 既定でチェックが入っており、50 件に達すると最も古い記録を自動削除します</li><li>「すべての記録を削除」— すべての記録を削除します（元に戻せません）</li></ol><h3>インポート</h3><figure><img src='/images/manual-10-records-import_j.png' alt='記録をインポート' width='1640' height='726' loading='lazy'></figure><ol><li>ファイルの選択 — 以前エクスポートした JSON を選択します</li><li>「インポート開始」— この記録をインポートします</li></ol><p><b>注意</b></p><ul><li>概要の平均回転数と安定電流は、値のある最後の段階の数値です。最高温度はセッション全体のピーク値です。</li><li>「平均RPM」の前の「≈」は、その段階の回転数が安定基準に達していないことを示します。</li><li>インポートできるのは JSON のみです。同じ記録を再度インポートすると上書きされます。内容が変更されたファイル、または同一ロットの本機以外のファイルは拒否されます。</li><li>エクスポートのファイル名は <code>motorlab_&lt;日付&gt;_&lt;時刻&gt;_&lt;型番&gt;[_&lt;メモ&gt;]</code> です。</li><li>「上限到達時に最も古い記録を自動上書き」のチェックを外すと、50 件に達したときに慣らしをスタートできなくなります。先に空きを確保する必要があります。</li><li>ソフトウェア更新と WiFi リセットのいずれでも、記録は消去されません。</li></ul>"
            )},
            {"id": "database", "t": "11. グローバル慣らしデータ庫", "html": (
                "<div class='manual-note'>世界中のプレイヤーと慣らし記録を共有します。本機が直接インターネットに接続して行います。インターネットに接続できる WiFi への接続が必要です（M1、Pro のどちらでも使用できます）。</div><h3>閲覧とダウンロード</h3><figure><img src='/images/manual-11-share_j.png' alt='グローバル慣らしデータ庫' width='1640' height='1742' loading='lazy'></figure><ol><li>「モーター型番」— 型番で絞り込みます</li><li>「国」— 国で絞り込みます</li><li>「完了状態」— 完了したかどうかで絞り込みます</li><li>モード — 慣らしモードで絞り込みます</li><li>「並べ替え」— 並び順を選択します</li><li>「表示件数」— 1 ページあたり 10、50、100 件のいずれかを選択します</li><li>「更新 (最新を取得)」— インターネットに接続して最新の 100 件を取得します</li><li>一覧 — 各記録の型番、共有者、国、回転数、安定値、日付を確認します</li><li>「ダウンロード」— 本機の「履歴」に保存します</li><li>「適用」— 保存し、レシピを慣らしページに適用します</li><li>ページ切り替え — 「前へ」「次へ」を押します</li></ol><h3>自分の記録を共有する</h3><figure><img src='/images/manual-11-share-upload_j.png' alt='共有の確認' width='1640' height='886' loading='lazy'></figure><ol><li>公開内容 — 公開される項目（型番、メモ、共有者、国、完全なデータ）を確認します</li><li>確認 — 押すとアップロードします</li></ol><p><b>注意</b></p><ul><li>共有は、「履歴」の記録の詳細で「グローバルデータ庫へシェア」を押して開始します。</li><li>アップロードした時点で公開に同意したものとみなされます。削除が必要な場合は <b>motorlab.tw@gmail.com</b> までご連絡ください。</li><li>ダウンロードした記録は検証されます。</li><li>インターネットに接続できない WiFi に接続している場合は、サーバーに接続できない旨のメッセージが表示されます。</li></ul>"
            )},
            {"id": "health", "t": "12. AI モーター健康管理（Pro）", "html": (
                "<div class='manual-note'>モーターごとに健康指紋を作成し、その後は定期的に再測定して、指紋作成以降の変化を確認します。比較対象はそのモーター自身であり、他の個体とは比較しません。<br><b>測定誤差：±5%</b></div><h3>モーター一覧</h3><figure><img src='/images/manual-12-health_j.png' alt='モーター一覧' width='1640' height='836' loading='lazy'></figure><ol><li>「+ モーター追加」— 1 個のモーターの健康指紋を作成します</li><li>モーターカード — カードをタップして詳細を表示します</li><li>「完全診断」— 磁力、内部損失、ブラシ接触を比較します</li><li>「クイック診断」— 内部損失のみを比較します</li><li>「名前変更」— このモーターの名前を変更します</li><li>「削除」— このモーターを削除します</li></ol><h3>モーター追加</h3><figure><img src='/images/manual-12-health-create_j.png' alt='モーター追加' width='1640' height='642' loading='lazy'></figure><ol><li>「モーター型番」— このモーターの型番を選択します（必須）</li><li>「メモ」— 識別用の文字を入力します（任意）</li><li>「指紋を作成」— 押すと指紋を自動的に作成します。約 7～8 分です</li></ol><h3>診断中</h3><figure><img src='/images/manual-12-health-progress_j.png' alt='診断中' width='1640' height='580' loading='lazy'></figure><ol><li>状態 — 「データ収集中」と表示されます</li><li>プログレスバー — 現在の進行状況を確認します</li><li>「強制中止」— 途中で終了します</li></ol><h3>診断結果</h3><figure><img src='/images/manual-12-health-result_j.png' alt='診断結果' width='1640' height='1876' loading='lazy'></figure><ol><li>比較対象 — 今回はどの回と比較しているかを確認します</li><li>結果表 — 各項目の「前回」「今回」「変化」を確認します</li><li>「確定」— 結果を閉じます</li></ol><h3>モーターの詳細</h3><figure><img src='/images/manual-12-health-detail_j.png' alt='モーターの詳細' width='1640' height='1090' loading='lazy'></figure><ol><li>モーター名 — どのモーターかを確認します</li><li>「健康指紋」— 指紋作成時の数値を確認します</li><li>「指紋作成以降の変化」— 各項目の「現在値」「指紋比」「測定誤差範囲」「位置」を確認します</li></ol><figure><img src='/images/manual-12-health-trend_j.png' alt='推移と診断履歴' width='1640' height='2750' loading='lazy'></figure><ol><li>「測定推移」— 起点は指紋を作成した回で、各項目はそれを 100% としています</li><li>「このグラフの読み方」— グラフの読み方の説明</li><li>「診断履歴」— 各回の診断の数値を確認します</li></ol><table class='manual-table'><thead><tr><th>位置</th><th>意味</th></tr></thead><tbody><tr><td>帯内</td><td>測定誤差範囲内。モーターが変化したことを意味しない</td></tr><tr><td>帯外</td><td>測定誤差範囲を超えている</td></tr><tr><td>帯外 ↑損失／帯外 ↓損失</td><td>範囲を超えており、損失の増加または減少を表示</td></tr></tbody></table><p><b>注意</b></p><ul><li>先にモーターの慣らしを完了してから指紋を作成してください。指紋はそのモーターの最良の状態を表します。</li><li>「このモーターの指紋は旧形式です。指紋を再作成してから診断してください。」と表示された場合は、メッセージに従って指紋を 1 回再作成してください。</li><li>システムは数値と変化を表示するのみで、採点は行わず、交換すべきかどうかの判断も行いません。</li><li>2 回連続して帯外になった場合に、実際の変化として扱うことを推奨します。</li><li>電流と回転数がともに上昇する場合が、摩耗に伴って接触面が増えていく状態です。片方だけの変化は該当しません。</li><li>モーターの洗浄または本格的なメンテナンスの後は、指紋を再作成してください。</li><li>履歴は 1 個あたり最大 50 回、本機全体で最大 20 個です。</li><li>診断中は電源を切らず、他のボタンを押さないでください。高温になると自動的に中止します。</li><li>内部損失およびブラシ関連の数値は、できるだけ近い温度で比較してください。</li></ul>"
            )},
            {"id": "bearing", "t": "13. ベアリング抵抗テスト", "html": (
                "<div class='manual-note'>ベアリングの滑らかさを測定します。どの版でも使用できます。完全停止時間が長いほど、ベアリングは滑らかです。<br><b>測定誤差：±10%</b></div><h3>テストを開始する</h3><figure><img src='/images/manual-13-bearing_j.png' alt='ベアリング抵抗テスト' width='1640' height='746' loading='lazy'></figure><ol><li>「テスト電圧」— 2.4 V または 3.0 V を選択します</li><li>「テスト開始」— 押すと最後まで自動で実行します</li></ol><h3>テスト中</h3><figure><img src='/images/manual-13-bearing-progress_j.png' alt='テスト中' width='1640' height='940' loading='lazy'></figure><ol><li>「段階」— 現在のステップを確認します</li><li>「現在 RPM」— リアルタイムの回転数を確認します</li><li>プログレスバー — 現在の進行状況を確認します</li></ol><h3>結果を見る</h3><figure><img src='/images/manual-13-bearing-result_j.png' alt='テスト結果' width='1640' height='922' loading='lazy'></figure><ol><li>「開始 RPM」— 通電を切る前の回転数</li><li>「完全停止時間」— 通電を切ってから停止するまでの秒数</li><li>「測定温度」— 照合用</li></ol><p><b>注意</b></p><ul><li>測定には、回転数の検出が正常であることが必要です。</li><li>表示されるのは時間のみです。同じモーターの異なる時期の時間同士、または異なるモーターの時間同士で比較してください。</li><li>再現性を確認するため、2～3 回テストすることを推奨します。</li></ul>"
            )},
            {"id": "brush", "t": "14. ブラシ接触安定テスト", "html": (
                "<div class='manual-note'>ブラシと整流子の接触が安定しているかを確認します。どの版でも使用できます。波形が安定しているほど＝接触が安定しています。<br><b>相対比較ツールのため、絶対誤差は規定しません。</b></div><h3>テストを開始する</h3><figure><img src='/images/manual-14-brush_j.png' alt='ブラシ接触安定テスト' width='1640' height='660' loading='lazy'></figure><ol><li>「テスト開始」— 押すと最後まで自動で実行します</li></ol><h3>テスト中</h3><figure><img src='/images/manual-14-brush-progress_j.png' alt='テスト中' width='1640' height='830' loading='lazy'></figure><ol><li>状態 — 「データ収集中」と表示されます</li><li>プログレスバー — 現在の進行状況を確認します</li></ol><h3>結果を見る</h3><figure><img src='/images/manual-14-brush-result_j.png' alt='テスト結果' width='1640' height='1334' loading='lazy'></figure><ol><li>落点図 — 滑らかなほど＝接触が安定</li><li>「平滑化」— ドラッグして曲線の平滑度を調整します（1～10）</li><li>「生データ雲」— チェックを入れると生データの分布を表示します</li><li>測定温度 — 照合用</li><li>「確定」— 結果を閉じます</li></ol><p><b>注意</b></p><ul><li>同じモーターの異なる時期同士、または同型番の異なる個体同士で比較してください。絶対値は見ないでください。</li><li>「確定」を押すと今回のグラフは消去されます。保存が必要な場合は、先にスクリーンショットを撮ってください。</li></ul>"
            )},
            {"id": "tamiya", "t": "15. タミヤモーター仕様", "html": (
                "<div class='manual-note'>タミヤ Mini 4WD® モーター 15 種の公式仕様の早見表を内蔵しています。</div><figure><img src='/images/manual-15-tamiya_j.png' alt='タミヤモーター仕様' width='1640' height='1432' loading='lazy'></figure><ol><li>Mini 4WD PRO シリーズ（両軸）— 6 種</li><li>Mini 4WD 標準シリーズ（片軸）— 9 種</li></ol><p><b>注意</b></p><ul><li>表の数値は、タミヤ公表の推奨負荷時のデータです。タミヤ発表の最新仕様を基準とします。</li><li>Ultra-Dash と Plasma-Dash は、公認競技会では使用禁止です。</li><li>本製品は株式会社タミヤ（TAMIYA）とは一切関係がなく、その許諾、協賛、保証を受けたものでもありません。</li></ul>"
            )},
            {"id": "settings", "t": "16. システム設定", "html": (
                "<div class='manual-note'>本機の各種設定です。システムの運転中は、このページでは「ホーム」のみ押せます。</div><h3>言語、モーターとシャーシ、ユーザー、WiFi</h3><figure><img src='/images/manual-16-settings-1_j.png' alt='システム設定（1）' width='1640' height='2066' loading='lazy'></figure><ol><li>「言語」— 言語を選択して「確定」を押すと、システムが再起動します（約 10 秒）</li><li>「モーターとシャーシ」— モーター型番と実車のシャーシを選択します。本機全体で共通です</li><li>「ユーザー設定」— 名前と国を入力します。各記録に書き込まれます</li><li>「WiFi 設定」— ホットスポットの名前とパスワードを変更します。保存後は再接続が必要です</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>言語</td><td>中文（繁體）／English／日本語</td><td>中文（繁體）</td></tr><tr><td>モーター型番</td><td>タミヤ 15 種</td><td>Hyper-Dash PRO</td></tr><tr><td>シャーシ</td><td>タミヤ 21 種。型番の軸タイプに応じて表示</td><td></td></tr><tr><td>名前／国</td><td>各 32 文字以内</td><td><code>--</code></td></tr><tr><td>SSID 名</td><td>1～32 文字</td><td>MotorTester</td></tr><tr><td>パスワード</td><td>8～32 文字</td><td>12345678</td></tr></tbody></table><h3>温度、平均回転数、校正</h3><figure><img src='/images/manual-16-settings-2_j.png' alt='システム設定（2）' width='1640' height='3088' loading='lazy'></figure><ol><li>「温度校正」— 表示温度が実際の温度とずれている場合に補正値を入力します</li><li>「過熱ロック」— 過熱ロック温度を設定します</li><li>「平均回転数の設定」— 許容差を選択します</li><li>「モジュール校正」— モーターを取り外してから実行します（下記を参照）</li><li>「端子電圧校正」— テスターで出力電圧を校正します（下記を参照）</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th><th>既定</th></tr></thead><tbody><tr><td>校正オフセット</td><td>−20～+20 °C</td><td>0</td></tr><tr><td>過熱ロック温度</td><td>25～60 °C</td><td>50</td></tr><tr><td>許容差</td><td>120～600 RPM</td><td>240</td></tr></tbody></table><h3>モジュール校正</h3><figure><img src='/images/manual-art-16-modcal.png' alt='モーターを取り外す' width='1640' height='520' loading='lazy'></figure><ol><li>モーター — 治具から取り外します</li><li>本機 — 端子には何も接続しません</li></ol><figure><img src='/images/manual-16-modcal-confirm_j.png' alt='モジュール校正の確認' width='1640' height='512' loading='lazy'></figure><ol><li>メッセージ — モーターが取り外されていることを確認します</li><li>確認 — 押すと本機が約 3 分間自動で運転し、完了すると「校正完了、自動適用しました」と表示されます</li></ol><h3>端子電圧校正</h3><figure><img src='/images/manual-art-16-termv.png' alt='テスターによる測定の概略図' width='1640' height='520' loading='lazy'></figure><ol><li>本機 — 端子にモーターを取り付けません</li><li>モーター端子 — 測定する位置</li><li>テスター — 直流電圧を測定します</li></ol><figure><img src='/images/manual-16-termv_j.png' alt='端子電圧校正' width='1640' height='1040' loading='lazy'></figure><ol><li>電圧 — 1～4 V を選択します</li><li>回転方向 — 正転または逆転を選択します</li><li>「開始 (10 秒出力)」— 押すとシステムが 10 秒間出力します</li><li>「残り」— 残り秒数を確認します</li><li>表 — テスターの読み値を対応するマスに入力します（全 8 マス）</li><li>「保存」— 8 マスすべてを入力した後に押します</li><li>「既定値に戻す」— 未校正の状態に戻します</li></ol><h3>アップグレード、更新、認証、その他</h3><figure><img src='/images/manual-16-settings-3_j.png' alt='システム設定（3）' width='1640' height='1974' loading='lazy'></figure><ol><li>「バージョンアップグレード」— ライセンスの状態を確認します。M1 版ではここでライセンスを取得できます</li><li>「ソフトウェア更新」— 現在のバージョンを確認し、「更新を確認」を押して新しいバージョンを取得します</li><li>「正規品認証」— 「デバイス ID」を確認します。公式サイトで認証できます</li><li>「RGB ステータスライトのシーン設定」— 「設定」を押してライトの設定に入ります</li><li>「エンジニアモード」— 技術者専用</li></ol><h3>ライセンス取得（M1 から Pro へのアップグレード）</h3><figure><img src='/images/manual-16-upgrade-m1_j.png' alt='M1 版のバージョンアップグレード' width='1640' height='550' loading='lazy'></figure><ol><li>「デバイス ID」— この本機の識別コード</li><li>「ライセンス取得」— 押した後、WiFi を選択してインターネットに接続します（以前接続した WiFi が範囲内にある場合は自動的に接続され、再度選択する必要はありません）</li></ol><figure><img src='/images/manual-16-wifi-login_j.png' alt='WiFi の選択' width='1640' height='1584' loading='lazy'></figure><ol><li>WiFi 一覧 — 自宅の WiFi を選択し、パスワードを入力します</li><li>「再スキャン」— 見つからない場合にもう一度スキャンします</li><li>「戻る」— 「システム設定」に戻ります</li></ol><figure><img src='/images/manual-16-license_j.png' alt='QR コードを読み取って決済' width='1640' height='2106' loading='lazy'></figure><ol><li>QR Code — インターネットに接続できる別の端末で読み取って決済します</li><li>「ライセンス検出状態」— 支払いが成功すると自動的にロックが解除されます。最長 10 分待機します</li></ol><h3>ソフトウェア更新</h3><ol><li>「ソフトウェア更新」で「更新を確認」を押します</li><li>WiFi を選択してインターネットに接続します（画面は上記の WiFi の選択と同じです。以前接続した WiFi が範囲内にある場合は自動的に接続されます）</li><li>新しいバージョンがある場合は、自動的にダウンロードして再起動し、ページが自動的に再読み込みされます</li></ol><h3>WiFi 一覧</h3><figure><img src='/images/manual-16-settings-4_j.png' alt='システム設定（4）' width='1640' height='978' loading='lazy'></figure><ol><li>記憶済みの WiFi — 最大 8 件。各 WiFi で「パスワード変更」を押せます</li><li>「WiFi を追加」— WiFi を 1 件、あらかじめ保存します</li><li>「WiFi 一覧をクリア」— 本機を譲渡する前に使用します。Pro ライセンスには影響しません</li><li>「ホーム」— ホームに戻ります</li></ol><figure><img src='/images/manual-16-wifi-add_j.png' alt='WiFi を追加' width='1640' height='1938' loading='lazy'></figure><ol><li>スキャンで見つかった WiFi — 保存するものをタップします</li><li>SSID — 手動で入力することもできます（非公開ネットワークを含む）</li><li>パスワード — この WiFi のパスワードを入力します</li><li>「保存」— 一覧に保存します</li></ol><h3>RGB ステータスライト</h3><figure><img src='/images/manual-16-rgb_j.png' alt='RGB ステータスライトの設定' width='1640' height='4292' loading='lazy'></figure><ol><li>「出力位置」— 「パネル」「パネル + 内蔵」「内蔵」のいずれかを選択します</li><li>「明るさ」— スライダーをドラッグします</li><li>「プレビュー」— 5 秒間試します。保存はしません</li><li>「適用」— 保存します</li><li>「状態」— この組に対応するシステム状態を選択します</li><li>「モード」— 「点灯」「点滅」「呼吸」のいずれかを選択します</li></ol><table class='manual-table'><thead><tr><th>項目</th><th>範囲</th></tr></thead><tbody><tr><td>明るさ</td><td>0～100%</td></tr><tr><td>状態</td><td>なし／待機／運転中／冷却中／過熱停止／一時停止</td></tr><tr><td>モード</td><td>点灯／点滅／呼吸</td></tr><tr><td>組数</td><td>5 組。上から順に照合</td></tr></tbody></table><p><b>注意</b></p><ul><li>現在温度が過熱ロック温度より 5 °C 以上高い状態が 10 秒続くか、温度センサーが警報を発すると、過熱ロックに入ります。解除するには「リセット」を押す必要があります。</li><li>型番とシャーシの軸タイプが合わない場合は、「AI スマート慣らし(beta)」「モーター慣らし」「モーターテスト」のいずれもスタートできません。</li><li>モジュール校正は、モーターを取り外し忘れた場合、自動的に中止されます。</li><li>端子電圧校正は、モーターまたは負荷を取り付けた状態では保存が拒否されます。</li><li>更新中は電源を切ったり、ブラウザを閉じたりしないでください。途中で電源が切れた場合は、自動的に旧バージョンに戻ります。</li><li>返金後は、本機がインターネットに接続したときに自動的に M1 に戻ります。</li><li>ホットスポットのパスワードを忘れた場合は、「18. WiFi リセット」を参照してください。</li></ul>"
            )},
            {"id": "safety", "t": "17. 安全と保護", "html": (
                "<h3>運転中の自動保護</h3><p>本機は、モーターを駆動するすべての処理において常時自動監視を行い、異常時は直ちに停止して「運転停止」の説明ダイアログを表示します。</p><figure><img src='/images/manual-17-fault_j.png' alt='「運転停止」ダイアログ' width='1640' height='470' loading='lazy'></figure><ol><li>タイトル — 「運転停止」と表示されます</li><li>説明 — 停止の原因と対処方法が表示されます</li><li>「確定」— 押すとダイアログを閉じます</li></ol><table class='manual-table'><thead><tr><th>保護</th><th>作動条件</th><th>動作</th></tr></thead><tbody><tr><td>モーター未検出</td><td>通電しているがモーター電流がない（未装着または配線の緩み）</td><td>3 秒以内に停止</td></tr><tr><td>モーター拘束</td><td>電流が大きいが回転しない</td><td>5 秒以内に停止</td></tr><tr><td>回転数信号なし</td><td>モーターに電流が流れているが回転数が 0 のまま（モーターが治具に未装着、またはセンサー異常）</td><td>4 秒以内に停止</td></tr><tr><td>出力短絡</td><td>出力端子がほぼ短絡状態</td><td>緊急停止（0.15 秒以内）</td></tr><tr><td>高温</td><td>温度センサーが警報を発する、または現在温度が過熱ロック温度より 5 °C 以上高い状態が 10 秒続く</td><td>停止してロック。解除するには「リセット」を押す必要があります</td></tr></tbody></table><ul><li>上の 4 項目の作動時は、ブザーが長音を 4 回鳴らします。問題を解消した後、そのまま再スタートできます。高温の場合は短音 5 回で、解除するには「リセット」を押す必要があります（下表を参照）。</li><li>電源容量が不足している場合は、画面上部に警告が表示され、設定電圧に達しないことがあります。</li></ul><figure><img src='/images/manual-17-banners_j.png' alt='画面上部の 2 つの警告' width='1640' height='442' loading='lazy'></figure><ol><li>「AP パスワードが既定 (12345678) のままです」のバナー — タップして「システム設定」を開き、パスワードを変更します</li><li>電源容量不足の警告 — 仕様に適合する電源装置に交換します</li></ol><h3>本体レベルの保護機能</h3><table class='manual-table'><thead><tr><th>機能</th><th>動作</th></tr></thead><tbody><tr><td>過熱保護</td><td>直ちにモーターを停止し、ビープ音を 5 回鳴らしてロックします。温度が下がった後、「リセット」を押すまで解除されません。高温のまま「リセット」を押すと、再びロックされます。ロック中は、ホームから入れるのは「モーター慣らし」と「モーターテスト」のみで、操作ページで押せるのは「リセット」と「ホーム」のみです</td></tr><tr><td>ソフトスタート／ソフトストップ</td><td>スタート時は 5 秒かけて段階的に昇圧し、停止時は 3 秒かけて段階的に降圧</td></tr><tr><td>電流上限</td><td>測定上限は 4 A。超えた場合、読み値は上限値で頭打ちになります（停止はしません。長時間の大電流は過熱保護を作動させることがあります）</td></tr><tr><td>起動保護</td><td>新しいバージョンの起動が連続して失敗した場合、自動的に前のバージョンに切り替えます</td></tr><tr><td>制御プログラム無応答保護</td><td>モーター出力を自動的に遮断して説明を表示します。そのまま再スタートできます。無応答が続く場合は自動的に再起動し、再接続後に 1 回通知します</td></tr></tbody></table><figure><img src='/images/manual-17-overheat_j.png' alt='過熱ロック中の画面' width='1640' height='1416' loading='lazy'></figure><ol><li>「過熱ロック」— 右上の状態表示</li><li>ステータスバー — 「過熱停止 — リセットで解除してください」と表示されます</li><li>「リセット」— 温度が下がった後に押して、ロックを解除します</li></ol><div class='manual-note'><b>電源装置の安全な使用（必ず守ってください）</b><br>本機には、<b>DC 5 V／6 A 以上</b>で安全規格の認証を取得した電源装置を使用してください。<br><b>仕様に適合しない電源装置（電圧が高すぎるもの、粗悪品、安全規格の認証がないものなど）を使用すると、本機が損傷し、火災を引き起こす危険があります。</b><br><b>仕様に適合しない電源装置の使用により生じた本機の故障または損害は、保証の対象外です。</b><br>出所不明の電源、または改造した電源を使用しないでください。</div>"
            )},
            {"id": "wifireset", "t": "18. WiFi リセット（復旧）", "html": (
                "<div class='manual-note'>ホットスポットの名前またはパスワードを忘れた場合に、ホットスポットを <code>MotorTester</code>／<code>12345678</code> にリセットします。</div><figure><img src='/images/manual-art-18-wifireset.png' alt='WiFi リセットの概略図' width='1640' height='480' loading='lazy'></figure><ol><li>本機の RESET ボタン — 5 秒間押し続けます</li><li>ブザー — ビープ音が 10 回鳴ります</li><li>本機 — 自動的に再起動します</li><li>スマートフォン、タブレット、またはパソコン — 既定の名前とパスワードで再接続します</li></ol><p>リセットされるのはホットスポットの名前とパスワードのみです。慣らしパラメーター、各種の校正と設定、Pro ライセンス、履歴、健康指紋、RGB 設定、記憶済みの WiFi はすべて保持されます。</p>"
            )},
            {"id": "faq", "t": "19. よくある質問", "html": (
                "<p><b>Q：更新後、モーターの回転方向が以前と逆になったのですが？</b><br>A：v3.10.1 以降、方向の表示を修正しました。現在は、画面上の正転がモーターの正転です。治具、ラベル、メモなどに方向を記入している場合は、併せて修正してください。</p><p><b>Q：健康診断で「今回の磁力の読みは信頼できません」と表示されます。このモーターは新品なのですが？</b><br>A：先に整流子とブラシを清掃してから、もう一度測定してください。<b>モーター内部に油を吹き付けないでください</b>。油が整流子に回ると、すべての電気的な測定が不正確になります。</p><p><b>Q：AI スマート慣らしが以前より長くかかるのはなぜですか？</b><br>A：現在は、1 回のセッションでそのモーターの最良の状態まで慣らしてから停止します。多くのモーターでは約 1.5～2 時間です。時間上限は 3h を推奨します。</p><p><b>Q：AI スマート慣らしの「スタート」がグレー表示になっているのですが？</b><br>A：3 つの場合があり、いずれも画面に理由が表示されます：未対応の型番を選択している場合、型番とシャーシの軸タイプが合わない場合、本機が運転中または過熱ロック中の場合です。</p><p><b>Q：トルク予測グラフで自分の線が標準線より下にあります。故障ですか？</b><br>A：そうとは限りません。同型番でも個体差はもともと大きく、線が標準線をやや下回ることはよくあります。</p><table class='manual-table'><thead><tr><th>問題</th><th>対処</th></tr></thead><tbody><tr><td>起動時にビープ音が鳴らない</td><td>電源が 5 V であることを確認</td></tr><tr><td>接続できるがページが開かない</td><td>URL の先頭が <code>http://</code> であることを確認。モバイルデータ通信をオフにする。ページを更新</td></tr><tr><td>「操作がタイムアウトしました。再試行してください」と表示される</td><td>多くは WiFi が不安定なことが原因。ページを更新してから再試行</td></tr><tr><td>長時間の慣らし中に端末の接続が切れた</td><td>本機の WiFi に再接続してページを更新。慣らしは本機側で継続しています</td></tr><tr><td>ホットスポットのパスワードを忘れた</td><td>「18. WiFi リセット」を参照</td></tr><tr><td>長音が 4 回鳴って自動停止した</td><td>画面に表示された原因を解消し、そのまま再スタート</td></tr><tr><td>「制御プログラムが一時的に応答しなくなったため、モーター出力を自動停止しました」または「本機は自動的に再起動しました」と表示される</td><td>これは保護動作であり、モーターの問題ではありません。確定を押した後、そのまま再スタートできます。繰り返し発生する場合は、電源を抜いて入れ直してください</td></tr><tr><td>スタートして数秒で自動停止する</td><td>画面に表示された原因を確認：モーターの接続不良、拘束、または短絡。電源供給も確認</td></tr><tr><td>モーターは回っているが回転数の表示が 0</td><td>反射ディスクと治具の位置合わせを確認。センサー部に強い光が直接当たらないようにする</td></tr><tr><td>過熱ロックが解除できない</td><td>温度が下がるのを待ってから「リセット」を押す</td></tr><tr><td>回転数モードで段階に「未達」と表示される</td><td>目標回転数を下げる。治具とセンサーを確認</td></tr><tr><td>AI スマート慣らしは 1 回のセッションで完了しますか</td><td>はい。慣らし完了と表示されれば、そのままレースに使用できます</td></tr><tr><td>慣らし済みかどうか分からないモーターは、先に慣らすべきですか</td><td>そのまま AI スマート慣らしを使用することを推奨します。慣らし済みのモーターは短時間で終了します</td></tr><tr><td>特性測定に数分かかりますが、正常ですか</td><td>正常です。全体で約 6～7 分です</td></tr><tr><td>3 回一致性の数値が大きめ</td><td>モーターがしっかり固定されているか確認して再測定。新品モーターはもともと大きめです</td></tr><tr><td>対応しているモーター</td><td>タミヤ Mini 4WD® の 130 タイプモーター（片軸、両軸）</td></tr><tr><td>電源装置の要件</td><td>DC 5 V／6 A 以上で、安全規格の認証を取得したもの。電源容量が不足すると画面に警告が表示されます。ケーブルが細すぎる場合や、ワット数の小さい電源装置でよく発生します。<b>仕様に適合しない電源は本機を損傷し、火災の危険があり、保証も適用されません</b>（17 章を参照）</td></tr><tr><td>ライセンス取得が接続の途中で止まる</td><td>WiFi のパスワードを入力し直すか、インターネットに接続できる別の WiFi に切り替える</td></tr><tr><td>Pro の返金後</td><td>本機がインターネットに接続したときに自動的に M1 に戻ります</td></tr><tr><td>「AP パスワードが既定 (12345678) のままです」のバナーが表示される</td><td>「WiFi 設定」でパスワードを変更</td></tr><tr><td>測定データはアップロードされますか</td><td>されません。グローバルデータ庫に入るのは、ご自身で共有した記録のみです</td></tr><tr><td>履歴が 50 件に達するとどうなりますか</td><td>既定では最も古い 1 件を自動的に上書きします（「管理」でオフにできます）。重要な記録は先にエクスポートしてください</td></tr><tr><td>ソフトウェア更新で記録は消えますか</td><td>消えません</td></tr><tr><td>更新に失敗すると使用できなくなりますか</td><td>なりません。自動的に前のバージョンに戻ります</td></tr><tr><td>待機中に電源を抜いてもよいですか</td><td>可能です。モーターが完全に停止し、画面に「適用中」の表示がなく、更新が実行中でない状態になるまで待ってください</td></tr><tr><td>開始できません（システムビジーまたは高温）と表示される</td><td>現在の処理が終了するのを待つか、「停止」を押してから操作</td></tr><tr><td>開始できません（電流センサー異常）と表示される</td><td>電源を切って入れ直す。それでも表示される場合はサポートに連絡</td></tr><tr><td>メモまたは名前の中の記号が置き換えられる</td><td><code>\" \\ { } [ ]</code> は自動的に近い記号に置き換えられます</td></tr></tbody></table>"
            )},
            {"id": "physics", "t": "20. 物理知識", "html": (
                "<div class='manual-note'>測定と慣らしで出てくる用語を、平易な言葉で説明します。</div><table class='manual-table'><thead><tr><th>用語</th><th>平易な説明</th></tr></thead><tbody><tr><td>定常状態</td><td>慣らしの指標がそれ以上向上しなくなった状態。つまり慣らしが完了した状態</td></tr><tr><td>慣らしのゴールデンポイント</td><td>向上がちょうど出尽くし、消耗がまだ始まっていない、最適な停止点。個体ごとに異なる</td></tr><tr><td>判定基準</td><td>慣らしの各段階をいつ次へ進めるかの基準</td></tr><tr><td>段階移行</td><td>慣らしが 1 つの段階から次の段階へ進むこと</td></tr><tr><td>安定電圧</td><td>段階が安定と判定された時点で、モーターに実際にかかっている電圧</td></tr><tr><td>安定許容差</td><td>十分に安定していると判定するために許容される変動範囲。小さいほど判定が厳しい</td></tr><tr><td>始動電圧</td><td>モーターを静止状態から回転させるのに必要な最低電圧。低いほど滑らか</td></tr><tr><td>整流火花</td><td>ブラシが整流子上で電流を切り替えるときの微小なアーク。接触面が滑らかなほど火花は小さい</td></tr><tr><td>減磁</td><td>磁石の磁力が不可逆的に弱くなること。ゴールデンポイントまで慣らしたら停止する。それ以上の慣らしは寿命の消耗</td></tr><tr><td>疑似導通</td><td>導電性の慣らしオイルによって数値が特に良く見える見かけ上の現象。実際の慣らしではない</td></tr><tr><td>KV 値</td><td>現在の回転数 ÷ モーター電圧（rpm/V）</td></tr><tr><td>モーター内部損失</td><td>モーターが無負荷回転時に自ら消費する電気。低いほど良いが、限りなく低くなるわけではない</td></tr><tr><td>トルク予測グラフ</td><td>このモーターの推算トルクと公式標準を同じグラフに表示したもの</td></tr><tr><td>I0（無負荷電流）</td><td>モーターの無負荷回転時の電流。同じ回転数では低いほど滑らか</td></tr><tr><td>T_loss（損失トルク）</td><td>モーター内部で自ら消費するトルク。低いほど良い</td></tr><tr><td>Tc（クーロン摩擦）</td><td>損失のうち回転数に依存しない部分</td></tr><tr><td>Km（品質係数）</td><td>同じ電気エネルギーでどれだけのトルクが得られるか。型番をまたいで比較可能</td></tr><tr><td>損失フィット R²</td><td>1 に近いほど、このデータは信頼できる</td></tr><tr><td>3 回一致性</td><td>3 回の測定における I0 の最大差</td></tr><tr><td>自然ドリフト</td><td>同じモーターでも測定のたびに数値がわずかに異なること。正常。単一の点ではなく傾向で見る</td></tr><tr><td>系統的な差</td><td>機器、治具、電源の違いによる全体的な偏り。同一の本機での前後比較が最も信頼できる</td></tr><tr><td>ベアリング抵抗</td><td>軸とベアリングの間の機械的な摩擦</td></tr><tr><td>ブラシ接触安定</td><td>ブラシと整流子の接触の安定度</td></tr><tr><td>リップル</td><td>電流に現れる細かく速い変動。安定しているほどブラシのなじみが良いことを表す</td></tr></tbody></table>"
            )},
            {"id": "leds", "t": "21. ステータスライトと通知音", "html": (
                "<h3>ステータスライト（既定の構成。「RGB ステータスライトのシーン設定」で変更できます）</h3><figure><img src='/images/manual-art-21-leds.png' alt='ステータスライトの概略図' width='1640' height='728' loading='lazy'></figure><ol><li>過熱ロック — 赤色の点滅。温度が下がってから「リセット」を押します</li><li>冷却中 — 緑色の呼吸</li><li>一時停止 — オレンジ色の高速点滅。「再開」を押すと慣らしを継続します</li><li>待機 — 青色の呼吸</li><li>運転中 — 緑色の点滅</li><li>消灯 — 対応する状態がない、またはオフになっています</li></ol><h3>通知音（カスタマイズ不可）</h3><figure><img src='/images/manual-art-21-beeps.png' alt='通知音の概略図' width='1640' height='832' loading='lazy'></figure><ol><li>短音 3 回＋長音 1 回 — 起動完了</li><li>2 回 — 測定またはテストの完了</li><li>3 回 — 慣らし完了</li><li>長音 1 回 — 設定により慣らしが一時停止し、「再開」が押されるのを待っています</li><li>短音 5 回 — 過熱ロック</li><li>長音 4 回 — モーターの故障による停止。画面にも同時に原因が表示されます</li><li>10 回 — WiFi リセットの作動。その後、自動的に再起動します</li></ol><p class='manual-contact'><b>問題の報告</b><br>以下を併せてご提供ください：ソフトウェアバージョン（「システム設定」の「ソフトウェア更新」）、版（ホームのタイトルの M1 または PRO）、問題の画面のスクリーンショット、運転中かどうか、再現手順。サポート：<b>motorlab.tw@gmail.com</b></p>"
            )},
        ],
    },
}


def _wrap_manual_tables(html_str):
    """把手冊表格包進 .manual-table-wrap —— 手機上文字換行,寬表格才在容器內捲動。"""
    return re.sub(r"(<table class='manual-table'>.*?</table>)",
                  r'<div class="manual-table-wrap">\1</div>', html_str, flags=re.S)

def build_manual_page(man_cfg, lang, src_html, i18n):
    """產生 /docs/user-manual/ 使用者手冊頁(左目錄 + 右章節,沿用 .guide-page 殼)。"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    s = man_cfg["i18n"][lang]
    secs = man_cfg["sections"][lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/docs/{man_cfg['slug']}/"
    home_url = f"{SITE}{lang_prefix}/"

    soup.html["lang"] = cfg["html_lang"]

    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    kw = s["keywords"]
    if lang != "en" and "en" in man_cfg["i18n"]:
        kw = kw + ", " + man_cfg["i18n"]["en"]["keywords"]
    set_meta("name", "keywords", kw)
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "article")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"],
            "href": f"{SITE}{hl_prefix}/docs/{man_cfg['slug']}/"
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/docs/{man_cfg['slug']}/"
    }))

    # JSON-LD: TechArticle + BreadcrumbList
    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": s["h1"],
        "description": s["description"],
        "inLanguage": cfg["html_lang"],
        "url": page_url,
        "author": {"@type": "Organization", "name": "MotorLab Team"},
        "publisher": {"@type": "Organization", "@id": SITE + "/#organization", "name": "MotorLab", "url": SITE + "/"},
        "isPartOf": {"@type": "WebSite", "@id": SITE + "/#website", "name": "MotorLab.tw", "url": SITE + "/"},
    }
    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": ui["bc_home"], "item": home_url},
            {"@type": "ListItem", "position": 2, "name": s["breadcrumb"], "item": page_url},
        ],
    }
    for data in (article_ld, breadcrumb_ld):
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    soup.body.clear()
    soup.body["class"] = "guide-page"

    nav_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
    )
    soup.body.append(BeautifulSoup(nav_html, "html.parser"))

    main_el = soup.new_tag("main")

    bc_html = (
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span></nav>'
    )
    hero_html = (
        f'<section class="lab-hero"><div class="container">{bc_html}'
        f'<div class="lab-eyebrow">{s["eyebrow"]}</div>'
        f'<h1 class="lab-hero-title">{s["h1"]}</h1>'
        f'<p class="lab-hero-p">{s["lead"]}</p>'
        f'</div></section>'
    )
    main_el.append(BeautifulSoup(hero_html, "html.parser"))

    # 目錄 + 章節:兩欄(.manual-layout)
    toc_items = "".join(f'<li><a href="#{x["id"]}">{x["t"]}</a></li>' for x in secs)
    sections_html = "".join(
        f'<section class="manual-section" id="{x["id"]}">'
        f'<h2>{x["t"]}</h2>{_wrap_manual_tables(x["html"])}</section>'
        for x in secs
    )
    body_html = (
        f'<section class="lab-section"><div class="container">'
        f'<div class="manual-layout">'
        f'<aside class="manual-toc"><div class="manual-toc-label">{s["toc_label"]}</div>'
        f'<ul>{toc_items}</ul></aside>'
        f'<div class="manual-body">{sections_html}'
        f'<p class="manual-fwnote">{s["fw_note"]}</p>'
        f'</div></div></div></section>'
    )
    main_el.append(BeautifulSoup(body_html, "html.parser"))

    soup.body.append(main_el)
    if footer_extracted is not None:
        soup.body.append(footer_extracted)

    return str(soup)


# ============================================================
# 舊網址轉址頁(工單 #34-3)
#   GitHub Pages 無法設 301,舊路徑放「立即 meta refresh + canonical」的轉址頁。
#   不加 noindex / hreflang / JavaScript,不進 sitemap.xml。新網址的頁面完全不動。
# ============================================================
def build_about_page(lang, src_html, i18n):
    """產生 /about/「關於 MotorLab」頁(工單 #37-4)。內容與結構化資料來自 articles_data.ABOUT,
    版面沿用文章頁(.guide-page / .guide-article / .guide-body)。"""
    soup = BeautifulSoup(src_html, "lxml")
    cfg = LANGS[lang]
    ui = UI_STRINGS[lang]
    s = ABOUT[lang]
    lang_prefix = "" if lang == "zh" else f"/{lang}"
    page_url = f"{SITE}{lang_prefix}/about/"
    home_url = f"{SITE}{lang_prefix}/"

    soup.html["lang"] = cfg["html_lang"]
    for sc in soup.find_all("script", {"type": "application/ld+json"}):
        sc.decompose()
    for tag in soup.find_all("link", {"rel": "alternate"}):
        tag.decompose()

    footer_el = soup.find("footer")
    footer_extracted = footer_el.extract() if footer_el else None
    _fix_footer_verify(footer_extracted, lang, i18n)

    if soup.title:
        soup.title.string = s["title"]

    def set_meta(attr, attr_val, content):
        tag = soup.find("meta", {attr: attr_val})
        if tag:
            tag["content"] = content

    set_meta("name", "description", s["description"])
    set_meta("name", "keywords", s["keywords"])
    set_meta("http-equiv", "Content-Language", cfg["html_lang"])
    set_meta("property", "og:type", "website")
    set_meta("property", "og:url", page_url)
    set_meta("property", "og:title", s["title"])
    set_meta("property", "og:description", s["description"])
    set_meta("property", "og:locale", cfg["og_locale"])
    set_meta("name", "twitter:title", s["title"])
    set_meta("name", "twitter:description", s["description"])

    canon = soup.find("link", {"rel": "canonical"})
    if canon:
        canon["href"] = page_url

    head = soup.head
    for hl_lang, hl_cfg in LANGS.items():
        hl_prefix = "" if hl_lang == "zh" else f"/{hl_lang}"
        head.append(soup.new_tag("link", attrs={
            "rel": "alternate", "hreflang": hl_cfg["html_lang"], "href": f"{SITE}{hl_prefix}/about/"
        }))
    head.append(soup.new_tag("link", attrs={
        "rel": "alternate", "hreflang": "x-default", "href": f"{SITE}/en/about/"
    }))

    for data in s["ld"]:
        sc = soup.new_tag("script", attrs={"type": "application/ld+json"})
        sc.string = json.dumps(data, ensure_ascii=False, indent=2)
        head.append(sc)

    soup.body.clear()
    soup.body["class"] = "guide-page"
    page_html = (
        f'<nav class="guide-nav"><div class="container">'
        f'<a class="brand" href="{home_url}"><span>MotorLab<span class="tag">.tw</span></span></a>'
        f'<a class="back-link" href="{home_url}">{ui["back_home"]}</a>'
        f'</div></nav>'
        f'<main><div class="container">'
        f'<nav class="breadcrumb" aria-label="Breadcrumb">'
        f'<a href="{home_url}">{ui["bc_home"]}</a><span class="sep">/</span>'
        f'<span class="current">{s["breadcrumb"]}</span>'
        f'</nav>'
        f'<article class="guide-article">'
        f'<h1>{s["h1"]}</h1>'
        f'<p class="guide-lead">{s["lead"]}</p>'
        f'<div class="guide-body">{s["body"].replace("<h4>", "<h2>").replace("</h4>", "</h2>")}</div>'
        f'</article>'
        f'</div></main>'
    )
    soup.body.append(BeautifulSoup(page_html, "html.parser"))
    if footer_extracted is not None:
        soup.body.append(footer_extracted)
    return str(soup)


REDIRECTS = [
    {
        "from": "benchmarks/tamiya-motor-full-lineup",
        "to": "benchmarks/tamiya-mini-4wd-motor-specs-list",
        "i18n": {
            "zh": {"title": "頁面已搬移 ｜ MotorLab", "body": "這個頁面已搬移。",
                   "link": "田宮 Mini 4WD® 全 15 款馬達規格對照表(含 PRO 系列)"},
            "en": {"title": "Page moved | MotorLab", "body": "This page has moved. ",
                   "link": "Tamiya Mini 4WD Motor Chart — All 15 Motors"},
            "ja": {"title": "ページを移動しました ｜ MotorLab", "body": "このページは移動しました。",
                   "link": "タミヤ Mini 4WD® 全 15 種モーター規格対照表(PRO シリーズ含む)"},
        },
    },
]


def build_redirect_pages():
    print()
    print("=== 舊網址轉址頁 ===")
    for r in REDIRECTS:
        for lang, t in r["i18n"].items():
            lang_prefix = "" if lang == "zh" else f"{lang}/"
            target = f"{SITE}/{lang_prefix}{r['to']}/"
            out_dir = f"{lang_prefix}{r['from']}"
            os.makedirs(out_dir, exist_ok=True)
            page = (
                "<!DOCTYPE html>\n"
                f'<html lang="{LANGS[lang]["html_lang"]}">\n'
                "<head>\n"
                '<meta charset="UTF-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
                f"<title>{t['title']}</title>\n"
                f'<link rel="canonical" href="{target}">\n'
                f'<meta http-equiv="refresh" content="0; url={target}">\n'
                "</head>\n"
                "<body>\n"
                f'<p>{t["body"]}<a href="{target}">{t["link"]}</a></p>\n'
                "</body>\n"
                "</html>\n"
            )
            out_path = f"{out_dir}/index.html"
            with open(out_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(page)
            print(f"  ✅ {out_path:<45} → {target}")


# ============================================================
# sitemap.xml:分類索引頁的 lastmod(工單 #34-2)
#   sitemap.xml 仍是手寫檔(含圖片／影片項目);這裡只維護 9 個分類索引頁的 lastmod
#   = 該索引所列文章中最新一篇的發表日(published)。其他項目的 lastmod 不動。
# ============================================================
def sync_sitemap_hub_lastmod(path="sitemap.xml"):
    with open(path, "r", encoding="utf-8", newline="") as f:
        sm = f.read()
    pub = {g["key"]: g["published"] for g in GUIDES}
    print()
    print("=== sitemap.xml:分類索引頁 lastmod ===")
    for h in HUBS:
        newest = max(pub[k] for k in h["include"])
        for lang in LANGS:
            lang_prefix = "" if lang == "zh" else f"{lang}/"
            loc = f"{SITE}/{lang_prefix}{h['slug']}/"
            pat = re.compile(r"(<loc>" + re.escape(loc) + r"</loc>\s*<lastmod>)[^<]+")
            sm, n = pat.subn(lambda m: m.group(1) + newest, sm)
            if n != 1:
                print(f"  ⚠ sitemap.xml 找不到(或重複){loc}")
            else:
                print(f"  ✅ {loc:<55} {newest}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(sm)


# ============================================================
# 主程式
# ============================================================
def main():
    if not os.path.exists(SRC):
        print(f"錯誤:找不到母版 {SRC}")
        print(f"請先把 index.html 複製為 {SRC} 作為母版。")
        sys.exit(1)

    with open(SRC, "r", encoding="utf-8") as f:
        src_html = f.read()

    # 韌體版號單一來源:母版用 __FW__ 佔位,建置時一律代入 MANUAL["fw"]。
    # (hero.badge 以前把版號寫死在翻譯字串裡,每次發版都漏改 —— 改成佔位符後不會再漏。)
    src_html = src_html.replace("__FW__", MANUAL["fw"])

    # 防呆:i18n 值內未跳脫的撇號會讓內嵌 <script> 語法錯誤 → 全站卡開機動畫。
    # 每個 i18n 行的未跳脫單引號應為偶數(key+value 成對);奇數 = 有裸撇號。
    _q_bad = []
    for _i, _ln in enumerate(src_html.split("\n"), 1):
        if re.match(r"^\s*'[\w.]+':", _ln) and len(re.findall(r"(?<!\\)'", _ln)) % 2:
            _q_bad.append((_i, _ln.strip()[:110]))
    if _q_bad:
        print("❌ 建置中止:i18n 引號不平衡(未跳脫撇號 → 會卡開機動畫,請改成 \\'):")
        for _i, _l in _q_bad:
            print(f"   L{_i}: {_l}")
        sys.exit(1)

    print("=" * 55)
    print("MotorLab.tw 多語言頁面產生器")
    print("=" * 55)

    i18n = extract_i18n(src_html)
    src_html = inject_data_articles(src_html, i18n)
    for lang in ("zh", "en", "ja"):
        print(f"  i18n[{lang}]: {len(i18n.get(lang, {}))} keys")
    print()

    # 防呆:body 的每個 data-i18n key,en/ja i18n 都必須覆蓋,否則該語言頁會 fallback 成中文。
    #   架構:zh 內容寫在 body(data-i18n 預設文字),en/ja 由 const i18n 覆蓋。
    #   這道閘擋住「zh 加了新 key、忘了加 en/ja i18n」的常見錯 → 建置中止,不會出漏翻的頁。
    _body_keys = set(re.findall(r'data-i18n="([a-zA-Z0-9._]+)"', src_html))
    _i18n_gap = []
    for _lang in ("en", "ja"):
        _miss = sorted(_body_keys - set(i18n.get(_lang, {})))
        if _miss:
            _i18n_gap.append((_lang, _miss))
    if _i18n_gap:
        print("❌ 建置中止:i18n 三語未同步(en/ja 缺 body key → 該語言頁會 fallback 成中文):")
        for _lang, _miss in _i18n_gap:
            print(f"   [{_lang}] 缺 {len(_miss)} 個:{', '.join(_miss[:20])}{' …' if len(_miss)>20 else ''}")
        print("   → 請在 index.src.html 的 const i18n 對應語言區塊補上這些 key。")
        sys.exit(1)

    for lang, cfg in LANGS.items():
        html_out = build_lang(src_html, lang, i18n)
        out_path = cfg["out"]
        out_dir = os.path.dirname(out_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<22} {size:>9,} bytes  ({cfg['html_lang']})")

    print()
    print("=== 文章分頁(/{type}/<slug>/,D23 分類)===")
    for guide in GUIDES:
        article_type = guide.get("type", "guides")
        for lang in ("zh", "en", "ja"):
            if lang not in guide["i18n"]:
                continue  # 該語言尚未撰寫該篇 → 跳過
            slug = guide["slug"]
            lang_prefix = "" if lang == "zh" else f"{lang}/"
            out_dir = f"{lang_prefix}{article_type}/{slug}"
            out_path = f"{out_dir}/index.html"
            os.makedirs(out_dir, exist_ok=True)
            html_out = build_guide_page(slug, lang, src_html, i18n, guide)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html_out)
            size = len(html_out.encode("utf-8"))
            print(f"  ✅ {out_path:<55} {size:>9,} bytes  ({lang})")

    print()
    print("=== Hub 索引頁(/{hub_slug}/,D27 curation)===")
    for hub in HUBS:
        for lang in ("zh", "en", "ja"):
            if lang not in hub["i18n"]:
                continue
            lang_prefix = "" if lang == "zh" else f"{lang}/"
            out_dir = f"{lang_prefix}{hub['slug']}"
            out_path = f"{out_dir}/index.html"
            os.makedirs(out_dir, exist_ok=True)
            html_out = build_hub_page(hub, lang, src_html, i18n)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html_out)
            size = len(html_out.encode("utf-8"))
            print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")

    print()
    print("=== 商品外觀頁(/system/<slug>/,D23 system 分類)===")
    sys_type = SYSTEM.get("type", "system")
    for lang in ("zh", "en", "ja"):
        if lang not in SYSTEM["i18n"]:
            continue
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}{sys_type}/{SYSTEM['slug']}"
        out_path = f"{out_dir}/index.html"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_system_page(SYSTEM, lang, src_html, i18n)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")

    print()
    print("=== 全球磨合資料平台(/lab/,GAS 後端)===")
    for lang in ("zh", "en", "ja"):
        if lang not in LAB["i18n"]:
            continue
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}lab"
        out_path = f"{out_dir}/index.html"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_lab_page(LAB, lang, src_html, i18n)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")
    if LAB["api_url"].startswith("PUT_"):
        print("  ⚠ LAB['api_url'] 尚未設定 — /lab/ 上線前要填入 GAS Web App URL")

    print()
    print("=== 正版查驗(/verify/,GAS verify_public / JSONP)===")
    for lang in ("zh", "en", "ja"):
        if lang not in VERIFY["i18n"]:
            continue
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}verify"
        out_path = f"{out_dir}/index.html"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_verify_page(VERIFY, lang, src_html, i18n)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")

    print()
    print("=== 意向調查(/presale/,GAS presale / JSONP)===")
    for lang in ("zh", "en", "ja"):
        if lang not in PRESALE["i18n"]:
            continue
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}presale"
        out_path = f"{out_dir}/index.html"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_presale_page(PRESALE, lang, src_html, i18n)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")
    if PRESALE["api_url"].startswith("PUT_"):
        print("  ⚠ PRESALE['api_url'] 尚未設定 — 表單先以「即將開放」訊息優雅降級,上線前填 GAS /exec URL")

    print()
    print("=== 使用者手冊(/docs/user-manual/,D23 docs 分類)===")
    man_type = MANUAL.get("type", "docs")
    for lang in ("zh", "en", "ja"):
        if lang not in MANUAL["i18n"]:
            continue
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}{man_type}/{MANUAL['slug']}"
        out_path = f"{out_dir}/index.html"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_manual_page(MANUAL, lang, src_html, i18n)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_out)
        size = len(html_out.encode("utf-8"))
        print(f"  ✅ {out_path:<45} {size:>9,} bytes  ({lang})")

    print()
    print("=== 關於 MotorLab(/about/,工單 #37-4)===")
    for lang in ("zh", "en", "ja"):
        lang_prefix = "" if lang == "zh" else f"{lang}/"
        out_dir = f"{lang_prefix}about"
        os.makedirs(out_dir, exist_ok=True)
        html_out = build_about_page(lang, src_html, i18n)
        with open(f"{out_dir}/index.html", "w", encoding="utf-8") as f:
            f.write(html_out)
        print(f"  ✅ {out_dir}/index.html  {len(html_out.encode('utf-8')):>9,} bytes  ({lang})")

    build_redirect_pages()
    sync_sitemap_hub_lastmod()

    print()
    print("完成!3 個語言版本 + 教學分頁 + 3 個 hub 索引頁 + 商品外觀頁 + /lab/ + /verify/ + 使用者手冊已產生。")
    print("=" * 55)


if __name__ == "__main__":
    main()
