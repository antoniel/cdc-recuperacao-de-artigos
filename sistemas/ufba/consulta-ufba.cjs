// Adaptador sem banco de triagem. Entrada e saída JSON por stdin/stdout.
const fs = require('node:fs');
const {lib, app, checkforSynonyms, splitDocument, highlight} = require('./fontes/lexico-ufba.cjs');
const request = JSON.parse(fs.readFileSync(0, 'utf8'));
console.log = () => {}; // O código original registra cada sinônimo no console.
let result;
if ('query' in request) {
    app.keywords = lib.removeRepeatedWords(lib.stopWordsRemovalPT(request.query.toLowerCase()).keywords);
    checkforSynonyms();
    result = app.keywords;
} else {
    app.keywords = request.keywords;
    const seen = new Set();
    result = [];
    for (const hit of request.hits) {
        const content = hit._source.content;
        const group = request.historico ? splitDocument(content, 'article') : [[content], [hit._id]];
        const [, ids] = highlight(group, 'article');
        for (const id of ids) {
            if (id && !seen.has(id)) {
                result.push([id, hit._score]);
                seen.add(id);
            }
        }
    }
}
process.stdout.write(JSON.stringify(result));
