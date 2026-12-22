// Vector PDF renderer for the TreeSheets drawing operation stream.
import 'dart:convert';
import 'dart:typed_data';
import 'dart:ui' show Offset;
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'core.dart';

String _xml(String s) => s.replaceAll('&','&amp;').replaceAll('<','&lt;')
    .replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&apos;');
String _hexColor(int c) {
  final r=c&255, g=(c>>8)&255, b=(c>>16)&255;
  return '#${r.toRadixString(16).padLeft(2,'0')}${g.toRadixString(16).padLeft(2,'0')}${b.toRadixString(16).padLeft(2,'0')}';
}
String _sheetSvg(Int32List ops, double width, double height) {
  final out=StringBuffer('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="$width" height="$height" viewBox="0 0 $width $height">');
  out.write('<g>');
  var i=0, penColor='#000000', brushColor='#ffffff', textColor='#000000';
  var penWidth=1.0, pen=true, brush=true, fontSize=12.0, fontStyle=0, dash='';
  int next() { if(i>=ops.length) throw const FormatException('Incomplete drawing operation'); return ops[i++]; }
  String stroke() => pen ? 'stroke="$penColor" stroke-width="$penWidth" stroke-linecap="round" stroke-linejoin="round"' : 'stroke="none"';
  String fill() => brush ? 'fill="$brushColor"' : 'fill="none"';
  var groupOpen=true;
  while(i<ops.length) {
    final code=next();
    if(code<0 || code>=Op.values.length) throw FormatException('Unknown drawing operation $code');
    switch(Op.values[code]) {
      case Op.pen:
        penColor=_hexColor(next()); penWidth=next().toDouble(); final d=next();
        dash=d==1?' stroke-dasharray="1,3"':d==2?' stroke-dasharray="6,4"':'';
        pen=true;
      case Op.noPen: pen=false;
      case Op.brush: brushColor=_hexColor(next()); brush=true;
      case Op.noBrush: brush=false;
      case Op.textColor: textColor=_hexColor(next());
      case Op.font: fontSize=next()*4/3; fontStyle=next();
      case Op.text:
        final x=next(), y=next(), n=next();
        if(n<0 || i+n>ops.length) throw const FormatException('Invalid text operation');
        final value=String.fromCharCodes(Int32List.sublistView(ops,i,i+n)); i+=n;
        final family=fontStyle&styleFixed!=0?'monospace':'sans-serif';
        final weight=fontStyle&styleBold!=0?'bold':'normal';
        final italic=fontStyle&styleItalic!=0?'italic':'normal';
        final decoration=[if(fontStyle&styleUnderline!=0)'underline',if(fontStyle&styleStrikethru!=0)'line-through'].join(' ');
        out.write('<text x="$x" y="${y+fontSize*0.82}" fill="$textColor" font-family="$family" font-size="$fontSize" font-weight="$weight" font-style="$italic"');
        if(decoration.isNotEmpty) out.write(' text-decoration="$decoration"');
        out.write('>${_xml(value)}</text>');
      case Op.line:
        final x1=next()+0.5,y1=next()+0.5,x2=next()+0.5,y2=next()+0.5;
        if(pen) out.write('<line x1="$x1" y1="$y1" x2="$x2" y2="$y2" ${stroke()}$dash fill="none"/>');
      case Op.lines:
      case Op.polygon:
        final polygon=code==Op.polygon.index, n=next();
        if(n<0 || i+n*2>ops.length) throw const FormatException('Invalid point list');
        final pts=<String>[];
        for(var k=0;k<n;k++) pts.add('${next()+0.5},${next()+0.5}');
        if(polygon) out.write('<polygon points="${pts.join(' ')}" ${fill()} ${stroke()}$dash/>');
        else if(pen) out.write('<polyline points="${pts.join(' ')}" fill="none" ${stroke()}$dash/>');
      case Op.rect:
        final x=next(),y=next(),w=next(),h=next();
        out.write('<rect x="$x" y="$y" width="$w" height="$h" ${fill()} ${stroke()}$dash/>');
      case Op.roundedRect:
        final x=next()+0.5,y=next()+0.5,w=next()-1.0,h=next()-1.0,rx=next()/100;
        out.write('<rect x="$x" y="$y" width="$w" height="$h" rx="$rx" ${fill()} ${stroke()}$dash/>');
      case Op.ellipse:
        final x=next()+0.5,y=next()+0.5,w=next()-1.0,h=next()-1.0;
        out.write('<ellipse cx="${x+w/2}" cy="${y+h/2}" rx="${w/2}" ry="${h/2}" ${fill()} ${stroke()}$dash/>');
      case Op.picture:
        final index=next(),fold=next(),x=next().toDouble(),y=next().toDouble(),w=next().toDouble(),h=next().toDouble();
        if(fold!=0) {
          final inset=w/6;
          out.write('<rect x="${x+inset}" y="${y+inset}" width="${w-2*inset}" height="${h-2*inset}" fill="none" stroke="#808080"/>');
          out.write('<path d="M ${x+w/3} ${y+h/2} H ${x+2*w/3} M ${x+w/2} ${y+h/3} V ${y+2*h/3}" fill="none" stroke="#808080"/>');
        } else if(index>=0) {
          final bytes=Sheet.image(index), jpeg=bytes.length>2 && bytes[0]==255 && bytes[1]==216;
          final mime=jpeg?'image/jpeg':'image/png', data=base64Encode(bytes);
          out.write('<image x="$x" y="$y" width="$w" height="$h" preserveAspectRatio="none" href="data:$mime;base64,$data" xlink:href="data:$mime;base64,$data"/>');
        }
      case Op.bend:
        final x=next()+0.5,y=next()+0.5,up=next()!=0;
        out.write('<path d="M $x ${up?y+8:y} Q $x ${up?y+4:y+4} ${x+4} ${y+4} H ${x+8}" fill="none" stroke="#808080"/>');
      case Op.scale:
        if(groupOpen) out.write('</g>');
        final sx=next()/1000,sy=next()/1000;
        out.write('<g transform="scale($sx $sy)">'); groupOpen=true;
    }
  }
  if(groupOpen) out.write('</g>');
  out.write('</svg>');
  return out.toString();
}
Future<Uint8List> renderSheetPdf(Sheet sheet) async {
  final size=sheet.size;
  if(size.width<=0 || size.height<=0) throw StateError('The document has no drawable area.');
  final svg=_sheetSvg(sheet.render(Offset.zero & size),size.width,size.height);
  final factor=[0.75,14400/size.width,14400/size.height].reduce((a,b)=>a<b?a:b);
  final w=size.width*factor,h=size.height*factor;
  final doc=pw.Document(compress:true);
  doc.addPage(pw.Page(
    pageFormat:PdfPageFormat(w,h,marginAll:0), margin:pw.EdgeInsets.zero,
    build:(_)=>pw.SvgImage(svg:svg,width:w,height:h,fit:pw.BoxFit.fill),
  ));
  return Uint8List.fromList(await doc.save());
}
