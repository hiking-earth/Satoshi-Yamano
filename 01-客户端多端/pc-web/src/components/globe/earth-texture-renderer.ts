/** 地球纹理解算器（earth-texture-renderer.ts）
 * 职责：读取地球纹理调色板与索引数据（earth-texture.json），按当前经纬度做逆正交投影逐像素采样，
 * 输出含大气散射与球面光照的 RGBA 像素；复用自旧版徒步地球的 NASA Blue Marble 渲染实现。
 */
import texture from './earth-texture.json';

const alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
function decode(s:string){if(typeof uni!=='undefined'&&typeof uni.base64ToArrayBuffer==='function')return new Uint8Array(uni.base64ToArrayBuffer(s));const out=new Uint8Array(Math.floor(s.length*3/4));let bits=0,value=0,n=0;for(const c of s){const k=alphabet.indexOf(c);if(k<0)continue;value=(value<<6)|k;bits+=6;if(bits>=8){bits-=8;out[n++]=(value>>bits)&255;}}return out.subarray(0,n);}
const pixels=decode(texture.indices),palette=texture.palette;
// 仅保留球面纹理与光照，不再叠加蓝色大气混色/外圈光晕（按反馈去掉边缘蓝光）。
/** Inverse orthographic sphere sampling, using NASA's geographic satellite composite. */
export function renderEarth(size:number,longitude:number,latitude:number){
 const data=new Uint8ClampedArray(size*size*4),half=size/2,rad=Math.PI/180,phi=latitude*rad,sp=Math.sin(phi),cp=Math.cos(phi);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
  const nx=(x+.5-half)/half,ny=(half-y-.5)/half,d=nx*nx+ny*ny;
  // 球体外不再绘制蓝色大气光晕（alpha 默认 0）
  if(d>1)continue;
  const nz=Math.sqrt(1-d),lat=Math.asin(Math.max(-1,Math.min(1,ny*cp+nz*sp))),lon=longitude*rad+Math.atan2(nx,nz*cp-ny*sp);
  const u=((lon/(2*Math.PI)+.5)%1+1)%1,v=.5-lat/Math.PI;
  // Blue Marble is equirectangular: interpolate neighboring texels and wrap
  // longitude so the texture seam stays continuous while the globe rotates.
  const rawX0=Math.floor(u*texture.width-.5),fx=u*texture.width-.5-rawX0;
  const x0=((rawX0%texture.width)+texture.width)%texture.width,x1=(x0+1)%texture.width;
  const sampleY=Math.max(0,Math.min(texture.height-1,v*texture.height-.5)),y0=Math.floor(sampleY),y1=Math.min(texture.height-1,y0+1),fy=sampleY-y0;
  const p00=pixels[y0*texture.width+x0]*3,p01=pixels[y0*texture.width+x1]*3,p10=pixels[y1*texture.width+x0]*3,p11=pixels[y1*texture.width+x1]*3;
  const texR0=palette[p00]+(palette[p01]-palette[p00])*fx,texR1=palette[p10]+(palette[p11]-palette[p10])*fx,texR=texR0+(texR1-texR0)*fy;
  const texG0=palette[p00+1]+(palette[p01+1]-palette[p00+1])*fx,texG1=palette[p10+1]+(palette[p11+1]-palette[p10+1])*fx,texG=texG0+(texG1-texG0)*fy;
  const texB0=palette[p00+2]+(palette[p01+2]-palette[p00+2])*fx,texB1=palette[p10+2]+(palette[p11+2]-palette[p10+2])*fx,texB=texB0+(texB1-texB0)*fy;
  // Keep the same Blue Marble surface colors as the web overview. Only add
  // restrained sphere shading, rather than recoloring oceans or darkening the
  // texture enough to make the client globe look like a different map theme.
  // 去掉边缘大气蓝光混色：只用原始地表色 × 球面光照；alpha 保留 1px 边缘抗锯齿
  const diffuse=Math.max(0,-nx*.35+ny*.25+nz*.90),light=.90+.10*diffuse,o=(y*size+x)*4;
  data[o]=texR*light;
  data[o+1]=texG*light;
  data[o+2]=texB*light;
  data[o+3]=Math.min(255,Math.max(0,(1-Math.sqrt(d))*half*255));
 }
 return data;
}
