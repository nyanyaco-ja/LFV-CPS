# ブロック単位 空間因子マップ

この図は、LFV（局所的破綻）のトリガー因子が「境界部」と「中央部」でどのように異なるかを示しています。
データソース: LFVブロックの分析結果（検出条件: SSIM ≥ 0.95 かつ Delta閾値超過）

```mermaid
graph TD
    A["<strong>LFV空間因子マップ</strong><br/>(ブロック単位分析)"]

    subgraph 境界部で多いトリガー
        direction TB
        B_Header["<strong>境界バイアス因子</strong>"]
        style B_Header fill:#ffadad,stroke:#a40000

        B_Header --> B0["Sharpness (シャープネス)<br/>境界3.8% vs 中央2.3%<br/>(1.65x)"]
        B_Header --> B1["Edges (エッジ)<br/>境界5.9% vs 中央3.7%<br/>(1.60x)"]
        B_Header --> B2["Artifact (ブロックノイズ)<br/>境界19.5% vs 中央16.2%<br/>(1.20x)"]
        B_Header --> B3["Noise (ノイズ)<br/>境界20.7% vs 中央17.9%<br/>(1.16x)"]
    end

    subgraph 中央部で多いトリガー
        direction TB
        C_Header["<strong>中央バイアス因子</strong>"]
        style C_Header fill:#a0c4ff,stroke:#0047ab

        C_Header --> C0["Texture (テクスチャ)<br/>中央19.2% vs 境界6.1%<br/>(中央が3.16x)"]
    end

    A --> B_Header
    A --> C_Header
```

## 結論

### 境界部のLFV主要因

**Sharpness (シャープネス)** が最も境界偏りが大きい（1.65x）

原因: パディング処理、境界条件、オーバーラップ処理の問題

### 中央部のLFV主要因

**Texture (テクスチャ)** が最も中央偏りが大きい（中央が3.16x）

原因: 複雑なテクスチャ領域の処理劣化