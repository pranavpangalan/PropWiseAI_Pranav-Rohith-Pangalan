'use strict';
const $=id=>document.getElementById(id), put=(id,msg)=>$(id).textContent=msg;
const money=v=>'₹'+Math.round(v).toLocaleString('en-IN');
const labels={locality:'Locality',property_type:'Home type',building_area_sqft:'Built-up (sq ft)',land_area_sqft:'Land (sq ft)',bedrooms:'Bedrooms',age_years:'Age (years)',road_width_ft:'Road (ft)',distance_station_km:'Station (km)',distance_school_km:'School (km)',distance_hospital_km:'Hospital (km)',demand_index:'Demand / 10'};
let version=0,pinVersion=0,loanVersion=0,pin,valid=true,auto=false;
function clearLoan(){loanVersion++;put('ltv-result','')}
function invalidate(){
  version++;$('empty-state').hidden=false;$('report').hidden=$('result').hidden=true;$('lender-property-value').value='';clearLoan();put('error','');
}
async function query(url,data){
  const res=await fetch(url,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
  const j=await res.json();if(!res.ok)throw Error(j.error||'Request failed');return j;
}
const map=L.map('map',{scrollWheelZoom:false,zoomControl:false,minZoom:9,maxZoom:18,zoomSnap:.25});
L.control.zoom({position:'topright'}).addTo(map);
const tiles=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',maxZoom:19});
const note=L.control({position:'bottomleft'});
note.onAdd=()=>{const el=L.DomUtil.create('div','tileNote');el.textContent='Coverage only · offline';return el};
let loaded=false;
tiles.on('tileerror',()=>{if(!loaded&&!note._map)note.addTo(map)}).on('tileload',()=>{loaded=true;note.remove()}).addTo(map);
const markers={},places=L.layerGroup().addTo(map);
const dot=L.circleMarker([0,0],{radius:9,color:'#fff',weight:3,fillColor:'#5eead4',fillOpacity:1,interactive:false});
function overview(){map.fitBounds(Object.values(centres),{padding:[54,48]})}
overview();
for(const [name,coords] of Object.entries(centres)){
  const w=innerWidth<600?name.length*6+14:name.length*7+22;
  const icon=L.divIcon({className:'marker',html:name,iconSize:[w,25],iconAnchor:[w/2,name==='OMR'||name==='Tambaram'?-11:36]});
  markers[name]=L.marker(coords,{icon,title:name}).addTo(map).on('click',()=>setPin(...coords,name));
  L.circle(coords,{radius:3000,color:'#5eead4',weight:1,dashArray:'4 4',fillOpacity:.07,interactive:false}).addTo(map);
  L.circleMarker(coords,{radius:5,color:'#126051',fillOpacity:1,interactive:false}).addTo(map);
}
dot.addTo(map);
function mark(name){
  put('map-locality-title',name?name+', Chennai':'Choose a supported locality');
  for(const [key,m] of Object.entries(markers))m.getElement().classList.toggle('active',key===name);
}
async function setPin(lat,lon,known){
  invalidate();const v=++pinVersion;valid=false;places.clearLayers();dot.setLatLng([lat,lon]);pin={lat,lon};
  if(auto)for(const k of ['station','hospital','school'])$('distance_'+k+'_km').value='';
  auto=false;put('amenity-status','Check distances for this location or find amenities near the pin.');
  put('pinTitle','Checking location…');put('pinInfo',lat.toFixed(5)+'° N · '+lon.toFixed(5)+'° E');
  try{
    const data=known?{locality:known,km:0}:await query('/api/location?lat='+lat+'&lon='+lon);
    if(v!==pinVersion)return;
    valid=true;$('locality').value=data.locality;mark(data.locality);
    put('pinTitle',data.locality+(data.km?' · '+data.km+' km from centre':' · locality centre'));
    if(!map.getBounds().contains([lat,lon]))map.panTo([lat,lon]);
  }catch(err){if(v===pinVersion){mark('');$('locality').selectedIndex=-1;put('pinTitle',err.message)}}
}
map.on('click',e=>setPin(e.latlng.lat,e.latlng.lng));
function choose(){const key=$('locality').value||Object.keys(centres)[0];setPin(...centres[key],key)}
$('locality').onchange=choose;$('resetPin').onclick=()=>{overview();choose()};choose();
$('valuation-form').oninput=()=>{invalidate();put('demand-value',$('demand_index').value+' / 10')};
$('amenity-button').onclick=async()=>{
  if(!valid)return put('amenity-status','Choose a supported location.');
  const v=pinVersion,btn=$('amenity-button');btn.disabled=true;put('amenity-status','Looking within 2.5 km…');
  const around='(around:2500,'+pin.lat+','+pin.lon+')';
  const q='[out:json][timeout:15];(nwr'+around+'[amenity~"^(school|hospital|clinic|college|pharmacy|university|doctors)$"];nwr'+around+'[railway~"^(station|halt)$"];node'+around+'[public_transport];);out center tags;';
  try{
    const res=await fetch('https://overpass-api.de/api/interpreter',{method:'POST',body:new URLSearchParams({data:q}),signal:AbortSignal.timeout(20000)});
    if(!res.ok)throw Error();
    const json=await res.json();if(v!==pinVersion)return;
    const found={},counts={Education:0,Health:0,Transit:0};places.clearLayers();
    for(const el of json.elements){
      const t=el.tags||{},p=el.center||el;if(!p.lat||!p.lon)continue;
      const point=[p.lat,p.lon],dist=map.distance([pin.lat,pin.lon],point)/1000;
      const k=t.railway?'station':t.amenity;
      const category=['school','college','university'].includes(k)?'Education':(t.railway||t.public_transport)?'Transit':'Health';
      counts[category]++;
      if(['station','school','hospital'].includes(k)&&dist<(found[k]??Infinity))found[k]=dist;
      const label=document.createElement('span');label.textContent=(t.name||category)+' · '+dist.toFixed(2)+' km';
      L.circleMarker(point,{radius:4,color:'#b06422',fillOpacity:.85}).addTo(places).bindPopup(label);
    }
    invalidate();auto=true;
    for(const k of ['station','hospital','school'])$('distance_'+k+'_km').value=found[k]?.toFixed(2)??'';
    put('amenity-status',Object.entries(counts).map(([k,n])=>k+' '+n).join(' · ')+'. Straight-line km from OpenStreetMap. Fill any missing distances manually.');
    map.setView([pin.lat,pin.lon],13);
  }catch{if(v===pinVersion)put('amenity-status','Map search unavailable. Check and enter distances manually.')}
  finally{btn.disabled=false}
};
function chart(change){
  const prices=[44886,40843,43594,46285,48137,51726,55273];
  const values=change?prices.slice(1).map((n,i)=>100*(n/prices[i]-1)):prices.map((n,i)=>i===5?4806:i===6?5135:Math.round(n/10.764));
  const w=Math.max(310,$('chart').clientWidth),h=w<570?195:250,pad=w<570?23:39;
  const y=n=>h-43-(n-Math.min(...values))/(Math.max(...values)-Math.min(...values))*(h-88);
  const pts=values.map((n,i)=>[pad+i*(w-2*pad)/(values.length-1),y(n)]);
  const line=pts.map(p=>p.join(',')).join(' ');
  const fmt=v=>change?v.toFixed(1)+'%':money(v);
  $('chart').innerHTML='<svg role="img" aria-label="'+values.map((v,i)=>(2019+i+Number(change))+' '+fmt(v)).join(', ')+'" viewBox="0 0 '+w+' '+h+'"><defs><linearGradient id="shade" x2="0" y2="1"><stop stop-color="#4eb798" stop-opacity=".38"/><stop offset="1" stop-color="#4eb798" stop-opacity=".02"/></linearGradient></defs>'+
    [43,h/2,h-43].map(a=>'<path d="M0 '+a+'H'+w+'" stroke="#314359" stroke-dasharray="4 4"/>').join('')+
    (change?'<path d="M0 '+y(0)+'H'+w+'" stroke="#839897"/>':'<polygon points="'+pad+','+(h-25)+' '+line+' '+(w-pad)+','+(h-25)+'" fill="url(#shade)"/>')+
    '<polyline fill="none" stroke="#5eead4" points="'+line+'" stroke-width="3" stroke-linejoin="round"/>'+
    pts.map(([x,a],i)=>'<g transform="translate('+x+','+a+')" text-anchor="middle" fill="#d7e9f8" font-size="'+(w<570?10:14)+'"><circle r="5" fill="#5eead4" stroke="white" stroke-width="2"/><text y="-14" font-weight="650">'+fmt(values[i])+'</text><text y="'+(h-a-5)+'">'+(2019+i+Number(change))+'</text></g>').join('')+'</svg>';
  $('change').setAttribute('aria-pressed',change);$('rate').setAttribute('aria-pressed',!change);
}
$('rate').onclick=()=>chart(false);$('change').onclick=()=>chart(true);
window.addEventListener('resize',()=>{if(!$('result').hidden)chart($('change').getAttribute('aria-pressed')==='true')});
function el(parent,tag,text,cls=''){
  const n=document.createElement(tag);n.textContent=text;n.className=cls;parent.append(n);return n;
}
function examples(id,items){
  const parent=$(id);parent.replaceChildren();
  for(const item of items){
    const card=el(parent,'article','');el(card,'small',item.bed+' BHK · '+item.kind);
    el(card,'strong',money(item.price));el(card,'div',item.label);el(card,'p',item.area+' sq ft · '+(item.date||'Advertised area'));
    if(item.url){const link=el(card,'a',(item.url.includes('housing.com')?'Housing.com':'Magicbricks')+' ↗');link.href=item.url;link.target='_blank';link.rel='noopener'}
  }
}
function render(d){
  $('empty-state').hidden=true;$('report').hidden=$('result').hidden=false;const x=d.input_summary;
  put('profile',x.locality+' • '+x.property_type+' • '+x.bedrooms+' BHK • '+x.building_area_sqft+' sq ft');
  put('price',money(d.predicted_value));put('sum',money(d.predicted_value));put('stats','');
  for(const [k,val] of [['90% calibrated range',money(d.low)+' – '+money(d.high)],['Per built-up sq ft',money(d.predicted_value/x.building_area_sqft)],['Model',d.model]]){
    el(el($('stats'),'div',k),'strong',val);
  }
  chart(false);put('base','Reference home '+money(d.base)+' · median numeric inputs and most frequent categories from the training set.');
  put('drivers','');const max=Math.max(1,...d.explanations.map(t=>Math.abs(t.impact)));
  for(const t of d.explanations){
    const row=el($('drivers'),'div','','driver'),head=el(row,'div','','flex');
    el(head,'span',t.feature);el(head,'strong',(t.impact<0?'−':t.impact>0?'+':'')+money(Math.abs(t.impact)),t.impact<0?'down':'');
    const bar=el(el(row,'div','','track'),'div','',t.impact<0?'neg':'');
    bar.style.width=49*Math.abs(t.impact)/max+'%';bar.style[t.impact<0?'right':'left']='50%';
  }
  put('review',d.reasons.length?'Closer review needed':'Standard review');
  put('similar',d.similar+' training examples share this locality and property type with built-up area within 25%.');
  put('reasons',d.reasons.join('. ')||'The property passes the size, input and range checks. Verify the estimate independently.');
  const table=document.createElement('table');$('inputs').replaceChildren(table);
  for(const cells of [['Feature','This home','Reference'],...Object.keys(labels).map(k=>[labels[k],x[k],typeof d.reference[k]==='number'?+d.reference[k].toFixed(2):d.reference[k]])]){
    const tr=el(table,'tr','');for(const val of cells)el(tr,'td',val);
  }
  put('trace','Report '+d.id+' · '+new Date(d.timestamp).toLocaleString('en-IN')+' · Pin '+d.pin.map(n=>n.toFixed(5)).join(', '));
  put('evidencePlace',x.locality+' / '+x.property_type);
  const ref=d.evidence.guideline;
  $('guideline').hidden=!ref;
  if(ref){
    put('guideline','Government reference only · '+money(ref.rate)+'/sq ft · effective '+ref.date+' · ');
    const link=el($('guideline'),'a',ref.name+' ↗');link.href=ref.url;link.target='_blank';link.rel='noopener';
  }
  put('salesNote',d.evidence.sales.length?'Registered sales supplied by the operator in the last 12 months.':'No verified sales available here for the past 12 months. Asking prices below are separate from completed sales.');
  examples('sales',d.evidence.sales);examples('listings',d.evidence.listings);
  if(!d.evidence.listings.length)put('listings','No matching listings in this snapshot.');
  $('lender-property-value').value=d.predicted_value;clearLoan();
  $('result').scrollIntoView({block:'start'});
}
$('valuation-form').onsubmit=async e=>{
  e.preventDefault();if(!valid)return put('error','Choose a pin within a supported locality.');
  const data={...pin};for(const k in labels)data[k]=$(k).tagName==='SELECT'?$(k).value:Number($(k).value);
  const v=++version,btn=$('valuation-submit');btn.disabled=true;put('error','Calculating…');
  try{const d=await query('/predict',data);if(v===version){put('error','');render(d)}}
  catch(err){if(v===version)put('error',err.message)}
  finally{btn.disabled=false}
};
$('loan').oninput=clearLoan;
$('loan').onsubmit=async e=>{
  e.preventDefault();const v=++loanVersion,property_value=+$('lender-property-value').value,loan_amount=+$('loan_amount').value;
  try{const d=await query('/lender-check',{property_value,loan_amount});if(v!==loanVersion)return;
    put('ltv-result',money(loan_amount)+' loan / '+money(property_value)+' property · '+d.ltv.toFixed(2)+'% LTV · '+d.band+' · Equity buffer '+money(d.equity_buffer));
    el($('ltv-result'),'p',d.suggested_workflow+'. This check does not determine loan eligibility.');
  }catch(err){if(v===loanVersion)put('ltv-result',err.message)}
};
$('print-report').onclick=()=>window.print();

const bar=$('progress');addEventListener('scroll',()=>{const h=document.documentElement;bar.style.width=(h.scrollTop/(h.scrollHeight-h.clientHeight)*100)+'%';},{passive:true});
