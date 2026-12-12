const { HyperFormula } = require("hyperformula")
const { readFileSync } = require("node:fs")
const { book, cached } = JSON.parse(readFileSync(0, "utf8"))
const engine = HyperFormula.buildFromSheets(book, { licenseKey: "gpl-v3", precisionRounding: 14 })
let total = 0
for (const [tab, rows] of Object.entries(book)) {
  const values = engine.getSheetValues(engine.getSheetId(tab))
  rows.forEach((row, i) => row.forEach((cell,j) => {
    if (typeof cell !== "string" || !cell.startsWith("=")) return
    const saved = cached[tab][i][j]
    const computed = values[i][j]
    const match = typeof saved === 'number' ? typeof computed === 'number' && Math.abs(computed-saved)<1e-6 : computed===saved
    if (!match) throw Error(JSON.stringify({tab, i, j, cell, computed, saved}))
    total += 1
  }))
}
const bridge=engine.getSheetId('Bridge')
const accuracy=engine.getSheetId('Accuracy')
const cell=(sheet,row,col)=>({sheet,row:row-1,col:col-1})
const original=engine.getCellValue(cell(accuracy,60,3))
engine.setCellContents(cell(bridge,18,8),[[5]])
if(engine.getCellValue(cell(accuracy,60,3))>=original) throw Error('Fuel price and EPS response')
process.stdout.write(String(total))
