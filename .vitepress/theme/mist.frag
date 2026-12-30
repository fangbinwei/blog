#version 300 es
precision highp float;
in vec2 uv;
uniform vec3 wind; // optical depth, travel time, viewport aspect ratio
uniform int light;
uniform vec4 lights; // sun or moon, lighthouse lens in cropped screen space
uniform sampler2D grain;
out vec4 color;

// Interpolate a fixed lattice, advecting the air rather than reseeding it.
float noiseAt(vec2 p) {
  vec2 f = fract(p);
  return texture(grain, (floor(p)+f*f*(3.-2.*f)+.5)/256.).r;
}
float billow(vec2 p) {
  const mat2 twist = mat2(1.84,1.03,-1.03,1.84);
  float n = noiseAt(p)*.5;
  p = twist*p;
  n += noiseAt(p)*.26;
  p = twist*p;
  n += noiseAt(p)*.14;
  p = twist*p;
  n += noiseAt(p)*.07;
  return n + noiseAt(twist*p)*.03;
}

void main() {
  float density = wind.x;
  float t = wind.y;
  vec2 pos = vec2((uv.x-.5)*wind.z,uv.y);
  float portrait = 1.-smoothstep(.9,2.,wind.z);
  // The distant bank drifts slowly. A closer current streams over it
  // while a few low tendrils peel off at the very front.
  float swell = billow(pos*vec2(1.42,3.)-vec2(.17,.045)*t+37.)-.5;
  vec2 front = pos*vec2(2.18,5.)-vec2(.62,.22)*t+vec2(.88,1.36)*swell;
  float bank = billow(front)-.5;
  float wisp = billow(pos*vec2(3.9,17.)-vec2(1.48,.30)*t+bank*2.4)-.5;
  float y = pos.y + .08*pos.x + .21*portrait;
  float rim = .58-y + .57*swell + .29*bank;
  float low = .29-y + .55*bank + .2*wisp + .17*pos.x;
  float rolling = smoothstep(-.18,.18,rim);
  float lead = .36*(.5-uv.x)+.25*(.52-y)+.16*(rolling-.5);
  lead += .58*bank+.32*wisp+.43*swell;
  // A broken, feathered front. At the handoff every pixel must be fully
  // covered, even when a gust has left a gap directly over the horizon.
  float envelope = 4.*density*(1.-density);
  float depth = density+clamp(lead,-.42,.38)*envelope;
  float veil = smoothstep(.0,1.,depth)*(.56+.44*density);
  veil = mix(veil,1.,smoothstep(.89,1.,density));

  // Pale rims face the low sun; valleys behind them sit in blue shadow.
  float ridge = exp(-abs(rim)*9.);
  float edge = exp(-abs(low)*13.);
  float scattering = .37+.47*swell+.53*bank+.27*wisp;
  scattering += .28*ridge+.18*edge-.12*rolling;
  scattering += .12*smoothstep(-.10,.06,low);
  vec2 source = vec2(mix(.13,-.19,portrait)*wind.z,.56-.23*portrait);
  vec2 delta = pos-source;
  float lamp = .70*exp(-dot(delta,delta)*4.);
  // Local pools of light disappear inside the thick bank, so a new
  // skyline can emerge without a jump in the position of its highlights.
  float diffusion = 1.-smoothstep(.64,.98,density);
  delta = pos-lights.xy;
  lamp += diffusion*exp(-dot(delta,delta)/(.006+.048*density));
  vec3 shade = vec3(.47,.62,.75);
  vec3 pearl = vec3(.99,.99,.975);
  vec3 glow = vec3(.19,.126,.048);
  if (light==2) {
    shade = vec3(.022,.061,.138);
    pearl = vec3(.235,.39,.57);
    glow = vec3(.12,.17,.22);
  } else if (light==1) {
    shade = vec3(.48,.425,.57);
    pearl = vec3(1.,.84,.82);
    glow = vec3(.29,.16,.044);
  }
  vec3 fog = mix(shade,pearl,clamp(scattering,0.,1.))+glow*lamp;
  if (light==2) {
    fog *= 1.-.6*smoothstep(.48,1.08,y);
    delta = pos-lights.zw;
    fog += vec3(.40,.27,.13)*diffusion*exp(-dot(delta,delta)/(.002+.019*density));
  }
  // Keep every channel within the premultiplied alpha, including the
  // brightest sunlit edges. WebKit can wrap overbright channels on readback.
  color = vec4(clamp(fog,0.,1.)*veil,veil);
}
