// Trechos do chatbot-cdc, Diego Novaes, licença MIT. Revisão e origem no README.
const lib = {
  removeRepeatedWords: function (keywords){
    //keywords = array of keywords
    let firstEl;
    
    let flagRemoved = false;

    if(keywords.length>0){
      //first element of the array if removed and the current array passed as parameter is changed
      firstEl = keywords.shift();
      //console.log(`Checking if '${firstEl}' is repeated`);

      //check for repeated element in the rest of array left
      let iK = keywords.indexOf(firstEl);

      if(iK > -1){
        //keywords changs with splice
        keywords.splice(iK, 1);

        //flag is necessary here. if i put the return here it would removed only one repteated match
        flagRemoved = true;
      }

      if(flagRemoved){
        //put it back to check if there is another keywords like that repeated to remove.
        //insert into the beggining the element removed
        keywords.unshift(firstEl);
        keywords = this.removeRepeatedWords(keywords);
      }else{
        //first option: algorithm didnt find a repetead word. so time to check next keyword in the array.
        ///since i already removed the first element, i just have pass the rest of keywords to function recursively
        keywords = this.removeRepeatedWords(keywords);
        keywords.unshift(firstEl);

        //if function didnt find a repetead keywords. it will return the keywords arr back as result. 
        //return keywords after this curly bracket
      }
    }
    return keywords;
  },
  stopWordsRemovalPT : function(claim){

      claim = " "+claim+" ";

      //remove comma, point, exclamation, interrogation marks
      regCharMarks = new RegExp(`(\\:)|(\\;)|(\\))|(\\()|(\\,)|(\\.)|(\\?)|(\\!)|(\\/)|(\\&)|(\\$)|(\\%)|(\\#)|(\\*)|(\\-)|(\\_)|(\\")|(\\')|(\\[)|(\\])|(\\{)|(\\})`, "g");
      claim = claim.replace(regCharMarks, " ");
      //remove double emptySpace
      regExpWhiteSpace = new RegExp("(\\s+)", "g");
      claim = claim.replace(regExpWhiteSpace, " ");

      //também contém palavras ou expressões aglutinadas: você = vc. 
      var stopwords = "vc eu meu sua seu suas seus poderia gostaria disto isso deste esse desta esta dessa essa menos mais assim ele ela eles elas dela dele nosso nossa apenas era eram sou uma umas um uns ou ao de da do das dos que em no na nos nas ter com sem nao não mas porem porém entretanto todavia ainda se os as pelo pela pelos pelas todo toda mesmo mesma lá me la las lo los ali cada so só somente todos nenhum";

      //verbos de ligação (#TODO: adicionar dps conjugação verbal)
      var conectingVerbs = "fui foi ser são sao serão serao sera será sido sendo foram";

      //outros verbos
      var otherVerbs = "faz fazem fez fizeram fazendo ir iram irão indo ido vi viu viram";

      //adverbios
      let adverbs = "como sempre depois através antes";
      let pronouns = "ante ate até após apos com contra desde entre para per perante por sob sobre trás tras"

      //var filter_romanianNumerals = "I II III IV V VI VII VIII IX X XI XII XIII XIV";
      filter_romanianNumerals = "";
      stopwords = stopwords+" "+filter_romanianNumerals+" "+conectingVerbs+" "+otherVerbs+" "+adverbs+" "+pronouns;
      stopwords = stopwords.split(" ");

      //ex9: R$ 754,00 -> r 75400 -> 75400
      var otherLetters = "r";
      otherLetters = otherLetters.split(" ");

      let regExp = new RegExp();

      var numerals = "0123456789";
      for(i=0;i<numerals.length; i++){
        regExp = new RegExp(`[${numerals}]+`, "ig");
        claim = claim.replace(regExp, "");
        //remove double emptySpace
        regExpWhiteSpace = new RegExp("(\\s+)", "g");
        claim = claim.replace(regExpWhiteSpace, " ");
      }

      //regExp removes a word contain vogals as described above and also remove the spaces besides the vowel. This expression is replaced for a single space
      for(i=0;i<otherLetters.length; i++){
        regExp = new RegExp("\\s"+otherLetters[i]+"\\s", "ig");
        claim = claim.replace(regExp, " ");
        //remove double emptySpace
        regExpWhiteSpace = new RegExp("(\\s+)", "g");
        claim = claim.replace(regExpWhiteSpace, " ");
      }

      //vowels and diactrics
      var articleVowels = "àaeiíouéèêëàâäîïùúûüôóö";
      articleVowels = articleVowels.split("");

      //regExp removes a word contain vogals as described above and also remove the spaces besides the vowel. This expression is replaced for a single space
      for(i=0;i<articleVowels.length; i++){
        regExp = new RegExp("\\s"+articleVowels[i]+"\\s", "ig");
        claim = claim.replace(regExp, " ");
        //remove double emptySpace
        regExpWhiteSpace = new RegExp("(\\s+)", "g");
        claim = claim.replace(regExpWhiteSpace, " ");
      }

      for(i=0;i<stopwords.length; i++){
        // \b pattern that checks for a word that contains exactly what is between \b
        // i = case insensitive, g = global search

        regExp = new RegExp("\\s"+stopwords[i]+"\\s", "ig");
        claim = claim.replace(regExp, " ");
        //remove double emptySpace
        regExpWhiteSpace = new RegExp("(\\s+)", "g");
        claim = claim.replace(regExpWhiteSpace, " ");
      }

      let arrKeywords = claim.split(" ");

      //some cases, the regExp left a '' as a word, this do the trick to remove them just in case.
      for(var i=0; i < arrKeywords.length; i++){
        if (arrKeywords[i] == '' || arrKeywords[i] == '.'){
          arrKeywords.splice(i, 1);
        }
      }

      return {claim: claim, keywords: arrKeywords}
      //keywords = functions.rmEmptySpace(keywords);
  },
};
const app = {keywords: [], synonyms: [
        ["volta", "reembolso", "devolução", "restituição", "indébito", "quantia", "estorno", "estornar"],
        ["tempo", "dias", "prazo"],
        ["uso", "vícios", "defeito", "falha"],
        ["pagamento", "cobrar", "cobrando", "cobrança", "cobrado", "quantia", "indebito", "indébito", "dívida", "divida"],
        ["anuncio", "anunciando", "publicidade", "propaganda", "enganosa", "enganado", "enganados"],
        ["produto", "produtos"],
        ["serviço", "servico", "serviços"],
        ["perigoso", "perigosos", "nocivo", "nocivos", "ferir", "matar"],
        ["quantidade", "quantidades", "unidade", "unidades"],
        ["arrependi", "arrependeu", "arrependimento"],
        ["plano", "consórcio", "consórcios", "consorcio", "consorcios", "prestação", "prestações"],
        ["passado", "informação"]
      ],};
function checkforSynonyms(){
    
  //check if keyword has synonyms
  //if it find that keywords has synonyms, it adds all the others keywords-synonyms in the array of synonyms
  let kw = app.keywords;
  flag = false;

  let arrSynIndex = [];

  for(var i=0; i < kw.length; i++){
    app.synonyms.forEach(function(ele, eli){
      //ele = element value,
      //eli =  element index

      //compares if element in array of synonyms is equal to keyword.
      //if it is indeed, it is removed from keywords array right away
      ele.forEach(function(val, vali){
        //console.log(`checking if ${kw[i]} == ${val}`);
        if(kw[i] == val){
          console.log(`found keyword synonym ${val}`);
          flag = true;
          app.keywords.splice(i, 1);
          i--;

          console.log(`Synonyms to add:\n ${app.synonyms[eli]}`);
          arrSynIndex.push(eli);
        }
      });
    });
  }

  if(flag){
    arrSynIndex.forEach(function(val, i){
      app.synonyms[val].forEach(function(word, iWord){
        if(app.keywords.indexOf(word) == -1){
          app.keywords.unshift(word);
        }
      });
    });
    /*
    var length = app.synonyms[eli].length;
    for(var j=0; j<app.synonyms[eli].length; j++){
      //puts the element in the first pos of array
      app.keywords.unshift(app.synonyms[eli][j]);
    }
    */
  }
}

//Highlight words in the article. if it doesnt find a match there. the article is excluded.
//also, depending of how data is structured (section or in articles) the highlight function return diff data struct
function highlight(content, dataStruct){
  //content = group of articles [0]=> articles content, [2]=> article id
  //kw = keywords that could be matched and hightlight content
  var kw = app.keywords;

  let kwords = "";

  for(var i in kw){
    // ?????
    if(kw[i]=="?"){
      kw[i]="\\?";
    }
    kwords += "\\b"+kw[i]+"\\b";
    if((parseFloat(i)+1) < kw.length){
      kwords += "|";
    }
  }

  regExp = new RegExp(kwords, "ig");

  if(dataStruct == "article"){

    if(typeof(content[0])==typeof("")){
      content = content[0].replace(regExp, function(match){
          return "<span class='b'>"+match+"</span>";
      });
      return content[0];

    }else if(typeof(content[0])== typeof {}){

      let groupArticles = [];
      let articles = [];
      let numberArticles = [];
      let foundBool = false;

      //for each article inside of object of articles, replace matchs for words in bold
      content[0].forEach(function(article, i){

        article = article.replace(regExp, function(match){
            foundBool = true;
            return "<span class='b'>"+match+"</span>";
        });

        //if in the current article wasnt found a match then it is removed in the code below
        if(foundBool){
          articles.push(article);
          numberArticles.push(content[1][i]);
          foundBool = false;
        }

      });
      groupArticles[0] = articles;
      groupArticles[1] = numberArticles;
      return groupArticles;

    }
  }else{
    content = content.replace(regExp, function(match){
        return "<span class='b'>"+match+"</span>";
    });
    return content;
  }
}

//split the content data string in the articles
//return an array o segments of this content string
function splitDocument(content, type){
  let articles=[];
  let numberArticles = [];

  //pattern for start of the article
  //original pattern at the beggining of the conception:
  //(?<![\w\d])Art(?![\w\d]) but negative lookbehind doesnt work in js (?!>)

  regExp = new RegExp("(?:^|\\s)Artigo([\\d]+)|(?:^|\\s)Art. ([\\d]+)");
  var startPosMatch = regExp.exec(content);

  let i=0;

  while(content.length>0 && (startPosMatch != null)){

    //.exec returns an array "result" containing [0] = the full string of characters matched, [1]..[n] substring matches if any.
    //[index] the 0-based index of the match in the string
    //[input] original string

    startPosMatch = regExp.exec(content);

    if(startPosMatch){
      articles[i] = startPosMatch[0];
      content = content.substr(startPosMatch.index+(startPosMatch[0].length), content.length-1);

      //try a match again, if it finds more matchs after removing the previous match. Then this documents has more than one article
      var endPosMatch = regExp.exec(content);
      if(endPosMatch){
        articles[i] = articles[i] + content.substr(0, endPosMatch.index-1); 
        content = content.substr(endPosMatch.index, content.length-1);
      }else{
        //not anymore articles was found.
        articles[i] = articles[i] + content;
        content = "";
      }

      //add the number of the article found
      numberArticles[i] = startPosMatch[2];
    }
    i++;
  }
  let groupArticles = [];

  groupArticles[0] = articles;
  groupArticles[1] = numberArticles;

  return groupArticles; 
}
module.exports = {lib, app, checkforSynonyms, splitDocument, highlight};
