# 第三方程式與動作來源

本目錄讀取下列專案的指定模組與動作。原始程式及 GLB 另行下載。版本與檔案雜湊見 [upstream.json](upstream.json)。

## 發行試片與重用程式

這次使用的 Humanoit 眼神程式、Mesh2Hair 髮絲外掛程式均採 MIT。可以商用、修改、併入閉源軟體及再散布。散布程式副本或其中重要部分，須連同著作權及授權聲明一起提供。MIT 不提供擔保。僅發行自有角色渲染的畫面，這兩份 MIT 授權沒有要求片尾署名、支付權利金或公開專案原始碼。配樂、人物素材和其他相依元件仍須分別取得所需權利。

- **Humanoit** 的[範圍說明](https://github.com/azakhary/humanoit/blob/ab8ca9cfab35c1709d89a0311c297e76a0df8811/LICENSES.md)列出原創程式和文件，以及 Soft Porcelain v1 的 `color.png`、`gray.png`、`normal.png` 三張貼圖。人物模型、綁定、其他圖像與第三方元件各有條款。SAFE-Hair 照片生髮的模型與參考資料組合限內部非商業研究。此處只引入 `eye-motion.js` 和相依的 `surface.js`，不使用上述模型、貼圖或照片服務。
- **Mesh2Hair** 的[授權分界](https://github.com/vibegameengine/mesh-2-hair/blob/c60789fc63832fad98aeb936698229a21e87273e/README.md#-license)區分 MIT 的主程式和 `plugin-mesh2hair`，以及 GPL-3.0-only 的 `studio-engine` 編輯器子模組。若對外散布兩者結合的應用程式，須遵守 GPLv3。此處由 Node 直接呼叫外掛中的曲面、流向、分區與追蹤模組，沒有下載、連結或散布該編輯器。
- **charbaby** 在此僅呼叫 `body_fit.py` 的幾何擬合。日後引入照片模型、權重或人體素材時請另查[元件說明](https://github.com/directed-games/charbaby/blob/cc93f6225e5e929a9e40f76e92c49c9fb28e04a9/LICENSES.md)與上游條款。**Handcraft** 只用手部旋轉和事件時序，下載時一併核對其 LICENSE 和 NOTICE。

## [azakhary/humanoit](https://github.com/azakhary/humanoit/tree/ab8ca9cfab35c1709d89a0311c297e76a0df8811)

```text
MIT License

Copyright (c) 2026 Avetis Zakharyan and Humanoit contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

[上游各項素材與相依套件的個別授權](https://github.com/azakhary/humanoit/blob/ab8ca9cfab35c1709d89a0311c297e76a0df8811/LICENSES.md)

## [directed-games/charbaby](https://github.com/directed-games/charbaby/tree/cc93f6225e5e929a9e40f76e92c49c9fb28e04a9)

```text
MIT License

Copyright (c) 2026 charbaby contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

[上游各項素材與相依套件的個別授權](https://github.com/directed-games/charbaby/blob/cc93f6225e5e929a9e40f76e92c49c9fb28e04a9/LICENSES.md)

## [vibegameengine/mesh-2-hair](https://github.com/vibegameengine/mesh-2-hair/tree/c60789fc63832fad98aeb936698229a21e87273e)

```text
MIT License

Copyright (c) 2026 VibeGameEngine

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## [kevintngo/handcraft](https://github.com/kevintngo/handcraft/tree/af2c578e6489afe88bf5dcc092a5da5cac11be68)

```text
MIT License

Copyright (c) 2026 Kevin Ngo

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

```text
Three.js

The MIT License

Copyright © 2010-2026 three.js authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```
