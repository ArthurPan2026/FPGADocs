#let navy = rgb("122945")
#let teal = rgb("007267")
#let mist = rgb("e9f5f3")
#let rule = rgb("c8d9de")
#let fonts = ("Libertinus Serif", "Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei")
#let ui = ("DejaVu Sans", "Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei")
#let publication(project,title,code,version,revision,status,lang,body) = {
  set document(title:project+" · "+title,author:project)
  set text(font:fonts,size:11pt,fill:navy,lang:lang)
  set par(leading:0.82em)
  set page(paper:"a4",margin:(x:21mm,top:24mm,bottom:23mm),fill:navy)
  set text(font:ui,fill:white)
  grid(columns:(1fr,auto),text(12pt,weight:"bold",project),text(11pt,code))
  v(10mm)
  line(length:100%,stroke:0.6pt+teal)
  v(29mm)
  for row in ("0011100","0111110","1100011","0111110","0011100"){
    grid(columns:7,gutter:1.6mm,..row.clusters().map(x=>rect(width:5.5mm,height:5.5mm,stroke:none,fill:if x=="1"{rgb("72e2c6")}else{rgb("203d5b")})))
    v(1.6mm,weak:false)
  }
  v(12mm)
  text(29pt,weight:"bold",title)
  v(5mm)
  text(16pt,fill:rgb("72e2c6"),project+"   /   "+version)
  v(1fr)
  line(length:100%,stroke:0.6pt+teal)
  grid(columns:(1fr,auto),text(11pt,status),text(11pt,revision))
  pagebreak()
  set text(font:fonts,fill:navy)
  set page(fill:white,header:context {set text(font:ui,size:8.5pt,fill:teal); project+"    /    "+version; h(1fr);title;line(length:100%,stroke:0.45pt+rule)},footer:context {set text(font:ui,size:8pt,fill:teal);code+"    ·    "+revision+"    /    "+status; h(1fr);counter(page).display("01")})
  show heading: h => block(above:14pt,below:10pt,sticky:true,text(font:ui,weight:"bold",size:if h.level==1{19pt}else{13pt},fill:if h.level==1{navy}else{teal},h))
  show link: set text(fill:teal)
  outline(title:if lang=="zh"{"目录"}else{"Contents"},depth:1)
  body
}
#let matrix(n,cells) = {
  set text(size:9pt,font:ui)
  set par(leading:0.55em)
  table(columns:n,stroke:none,inset:6pt,fill:(_,y)=>if y==0{navy}else if calc.odd(y){mist}else{rgb("f6f9fa")},
    table.header(..cells.slice(0,n).map(t=>text(white,weight:"bold",t))),..cells.slice(n))
}
#let note(t) = block(width:100%,inset:10pt,fill:mist,stroke:(left:2pt+teal),t)
#let chapter(t) = {pagebreak(weak:true);heading(level:1,t);line(length:100%,stroke:1pt+teal)}
#let sample(t) = {set par(leading:0.5em);block(fill:rgb("f2f5f8"),width:100%,inset:8pt,text(font:("DejaVu Sans Mono",..ui),size:8.5pt,t))}
