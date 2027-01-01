#version 300 es
precision highp float;
uniform float nightfall;
uniform vec2 dawn; // morning weight, daylight shared with the page
uniform bool study;
uniform float time;
uniform highp int landscape;
uniform highp int season;
uniform vec3 orbit;
uniform sampler2D dayMap;
uniform sampler2D nightMap;
uniform sampler2D airLayers;
uniform sampler2D airMotion;
uniform sampler2D airFlags;
uniform vec3 camera;
in vec3 texCoord;
in vec2 uv;
flat in int kind;
flat in float opacity;
flat in float phase;
flat in vec4 tileRect;
out vec4 color;

float seaReflection(vec2 st) {
  float depth = st.y-orbit.z;
  float along = 2.2*(st.x-orbit.x)/(.034+.17*max(depth,0.));
  return exp(-along*along)*smoothstep(-.01,.003,depth)*(1.-smoothstep(.08,.32,depth));
}

vec3 morning(vec2 st, vec3 day, vec3 night) {
  // Diffuse light reaches the cliffs and sea before direct sunlight does.
  float light = dawn.y;
  float mist = 4.*light*(1.-light);
  vec3 base = mix(night,day,light);
  base *= mix(vec3(1.),vec3(.89,.995,1.065),mist);
  if (landscape == 3) {
    // Both exposures contain a silver path. Subdue it while both discs
    // are below the horizon, then let the sun light the wave crests.
    float path = seaReflection(st);
    float shadow = 1.-smoothstep(.025,.18,abs(nightfall-.5));
    base *= 1.-.165*path*shadow;
    float rise = (1.-smoothstep(.33,.457,nightfall))*smoothstep(0.,.26,nightfall);
    vec2 d = vec2(2.6*(st.x-orbit.x),st.y-orbit.z+.08);
    float glow = exp(-dot(d,d)*26.);
    float facet = smoothstep(.43,.94,dot(day,vec3(.24,.66,.10)));
    base += rise*(vec3(.105,.068,.012)*glow+vec3(.20,.135,.04)*path*facet);
  }
  return base;
}

vec3 evening(vec2 st, vec3 day, vec3 night) {
  // Retain the published experiment's symmetric, sine-shaped afterglow.
  if (study) {
    float dusk = sin(3.14159*nightfall);
    float afterglow = exp(-pow(abs(st.y-orbit.z)*4.5,2.))*smoothstep(.27,.62,st.x);
    vec3 base = mix(day,night,smoothstep(0.,1.,nightfall));
    base *= mix(vec3(1.),vec3(1.16,.74,.81),dusk);
    return base + vec3(.39,.108,.03)*afterglow*dusk*smoothstep(.08,.49,day.b);
  }
  if (nightfall <= 0.) return day;
  // Fade the coast into the night exposure as the moon rises.
  float nightStart = landscape == 3 ? .92 : .79;
  if (nightfall >= nightStart) return night;
  float sunset = smoothstep(.0,.26,nightfall);
  float blueHour = smoothstep(.26,nightStart,nightfall);
  float sunlight = 1.-smoothstep(.29,.51,nightfall);

  // Fit the band of warm light to each local horizon, in panorama space.
  // Clouds stay luminous on their sun-facing edges, valleys fall into violet.
  vec2 delta = vec2(2.2*(st.x-orbit.x), st.y-orbit.z+.05);
  float height = abs(delta.y);
  float band = exp(-height*height*16.);
  float aureole = exp(-dot(delta,delta)*11.);
  float skyline = landscape == 4 ? 1.-smoothstep(.46,.555,st.y) : 1.;
  aureole *= skyline*sunlight;
  float luma = dot(day,vec3(.24,.66,.10));
  float bright = smoothstep(.34,1.,luma);
  float haze = smoothstep(.09,.8,luma);
  float warmth = band*(.38+.62*aureole)*(1.-smoothstep(.36,.70,nightfall));
  vec3 shade = mix(day,night,.43)*vec3(.86,.78,.91);
  shade *= 1.-.19*(1.-haze);
  shade += haze*vec3(.089,.049,.095);
  shade += bright*vec3(.17,.066,-.034);
  shade += warmth*haze*vec3(.36,.104,-.165);
  shade += aureole*(.20+.80*haze)*vec3(.20,.12,.015);

  // Low offshore sun. The bright facets already present in the water
  // break the reflection into short strokes, leaving dark troughs between.
  if (landscape == 3) {
    float reflection = 1.-smoothstep(.28,.39,nightfall);
    shade += vec3(.47,.32,.095)*seaReflection(st)*reflection*smoothstep(.43,.94,luma);
  } else if (landscape == 4) {
    shade += vec3(.33,.15,.012)*bright*smoothstep(.48,.63,st.y);
  }
  // Reuse actual illuminated windows and lamps from the night exposure.
  float lamp = smoothstep(.12,.62,night.r-night.b*.68)*smoothstep(.29,.84,night.r);
  shade = mix(shade, max(shade,night*vec3(1.12,1.,.87)),lamp*(landscape==3 ? .85 : .52));
  if (landscape == 1) {
    // Let the warm interior emerge down the carriage. The colour of the
    // night exposure keeps the effect off the metal posts and luggage rack.
    vec2 car = st*vec2(2172.,724.)-vec2(1645.,479.);
    float row = smoothstep(-12.,-6.,car.x)*(1.-smoothstep(99.,108.,car.x));
    float glass = row*(1.-smoothstep(15.,22.,abs(car.y+.16*car.x)));
    float warm = smoothstep(.54,.87,night.r)*smoothstep(.11,.27,night.r-night.b);
    float bay = clamp(floor((car.x+9.)/18.8),0.,5.);
    float lit = smoothstep(.057,.144,nightfall-.021*bay);
    vec3 cabin = mix(day*vec3(1.,.92,.83),night*vec3(1.02,1.,.96),lit);
    shade = mix(shade,cabin,.68*glass*warm);
  }
  // Cross directly from dusk to night, so windows never dim in between.
  return mix(mix(day,shade,sunset),night,blueHour);
}

vec3 twilight(vec2 st, vec3 day, vec3 night) {
  if (dawn.x <= 0.) return evening(st,day,night);
  vec3 sky = morning(st,day,night);
  if (dawn.x >= 1.) return sky;
  return mix(evening(st,day,night),sky,dawn.x);
}

vec3 panorama(vec2 st) {
  // Match the resting poster more closely while the sky changes, then
  // ease back to full mip filtering in motion. The airship's hull and
  // background mask must always use the same unmodified filter.
  float bias = landscape != 2 && !study ? -.5*(1.-smoothstep(.1,.75,camera.z)) : 0.;
  if (nightfall <= 0.) return texture(dayMap,st,bias).rgb;
  if (nightfall >= 1.) return texture(nightMap,st,bias).rgb;
  return twilight(st, texture(dayMap,st,bias).rgb, texture(nightMap,st,bias).rgb);
}

vec4 detail(float frame, float light) {
  vec2 cell = vec2(mod(frame,6.), floor(frame/6.) + 4.*light);
  vec2 pixel = tileRect.xy + tileRect.zw*.5*(uv+1.);
  if (kind <= -7) return texture(airFlags,(cell+pixel/vec2(160.,52.))/vec2(6.,8.));
  if (kind == -4) {
    cell = vec2(mod(frame,16.),floor(frame/16.)+6.*light);
    pixel += cell*tileRect.zw;
  } else {
    pixel += cell*vec2(100.,176.);
  }
  return texture(airMotion,pixel/vec2(textureSize(airMotion,0)));
}

vec4 movingDetail(float light) {
  // A sharp edge at every angle. Crossfading silhouettes doubles the tips.
  if (kind == -4) return detail(mod(floor(phase+.5),96.),light);
  float i = floor(phase);
  return mix(detail(i,light),detail(mod(i+1.,24.),light),fract(phase));
}

// A continuous density field for cloud banks and sea foam.
float density(vec2 q) {
  vec2 i = floor(q);
  vec2 f = fract(q);
  f *= f*(3.-2.*f);
  vec4 h = dot(i,vec2(.1031,.1379))+vec4(0.,.1031,.1379,.241);
  h = fract(h);
  h = fract((h+31.7)*h*(h+7.53));
  return mix(mix(h.x,h.y,f.x),mix(h.z,h.w,f.x),f.y);
}

void main() {
  if (kind == -1) {
    color = vec4(panorama(texCoord.xy/texCoord.z),1.);
    return;
  }
  if (kind == -2 || kind == -3) {
    vec2 at = .5*(uv+1.);
    vec3 rgb;
    float alpha;
    if (kind == -2) {
      // Restore the clouds behind the original hull. They sit much farther
      // from the lens, so they travel less than the ship on a camera move.
      vec2 edge = min(at,1.-at)*vec2(736.,656.);
      alpha = smoothstep(1.,34.,min(edge.x,edge.y));
      at -= camera.xy*vec2(.038,.013)*alpha;
      at.y /= 3.;
      rgb = twilight(texCoord.xy,texture(airLayers,at).rgb,texture(airLayers,at+vec2(0.,1./3.)).rgb);
    } else {
      // Coverage is a separate Cycles pass: sky is visible between the ropes.
      alpha = texture(airLayers,vec2(at.x,(at.y+2.)/3.)).r;
      alpha = smoothstep(.025,.76,alpha);
      rgb = panorama(texCoord.xy);
    }
    color = vec4(rgb*alpha,alpha);
    return;
  }
  if (kind <= -4) {
    vec2 edge = .5*(1.-abs(uv))*tileRect.zw;
    float alpha = smoothstep(1.,6.,min(edge.x,edge.y));
    if (nightfall <= 0.) color = movingDetail(0.);
    else if (nightfall >= 1.) color = movingDetail(1.);
    else {
      vec4 day = movingDetail(0.), night = movingDetail(1.);
      float coverage = mix(day.a,night.a,nightfall);
      vec3 rgb = twilight(texCoord.xy,day.rgb/max(day.a,.001),night.rgb/max(night.a,.001));
      color = vec4(rgb*coverage,coverage);
    }
    color *= alpha;
    return;
  }
  vec2 p = abs(uv);
  float r = dot(p,p);
  vec3 tint = vec3(1.,.84,.50);
  float light;
  if (kind == 7) {
    bool moon = nightfall >= .5;
    float d = sqrt(r);
    float edge = max(.005, fwidth(d));
    float body = 1.-smoothstep(.24-edge,.24+edge,d);
    if (moon) {
      // Leave the unlit limb very faintly visible in the reflected light.
      float shadow = 1.-smoothstep(.21-edge,.21+edge,length(uv-vec2(.112,-.055)));
      tint = vec3(1.,.94,.76);
      body *= 1.-.97*shadow;
    } else {
      float setting = smoothstep(.06,.49,nightfall);
      tint = mix(vec3(1.,.91,.51),vec3(1.,.55,.2),setting);
      tint -= vec3(0.,.29,.69)*uv.y;
      tint += vec3(0.,.07,.09)*exp(-36.*r);
    }
    if (landscape != 1) {
      body = 1.-smoothstep(.15-edge,.15+edge,d);
      tint = moon ? vec3(.88,.935,1.) : mix(vec3(1.,.985,.874),vec3(1.,.58,.24),smoothstep(.0,.45,nightfall));
    }
    if (!moon && !study) {
      float setting = smoothstep(.06,.26,nightfall);
      vec3 sunset = vec3(1.,.995,.824)-vec3(0.,.14,.64)*uv.y;
      // Interpolate once. The intermediate orange tint hides the pale disc
      // in the coastal haze just after it rises.
      if (landscape == 3) tint = vec3(1.,.985,.874);
      tint = mix(tint,sunset,setting);
    }
    float horizon = phase;
    if (landscape == 1) {
      // Horizon under the solar disc at ten-pixel intervals. In summer a
      // low cloud crosses the ridge, in the other paintings it clears it.
      const vec4 skyline[13] = vec4[](
        vec4(436.,494.,494.,495.),vec4(433.,493.,494.,494.),vec4(423.,495.,496.,495.),
        vec4(417.,486.,491.,492.),vec4(421.,465.,483.,490.),vec4(422.,457.,474.,489.),
        vec4(412.,455.,468.,485.),vec4(413.,458.,472.,485.),vec4(410.,448.,468.,472.),
        vec4(391.,442.,455.,471.),vec4(379.,442.,449.,462.),vec4(381.,441.,434.,458.),
        vec4(374.,446.,434.,444.)
      );
      float sampleX = clamp(6.+uv.x*15.6,0.,11.999);
      int i = int(sampleX);
      float crest = mix(skyline[i][season],skyline[i+1][season],fract(sampleX));
      horizon += (crest-724.*orbit.z)/156.;
    } else if (landscape == 4) {
      // Local saddle sampled every .005 of the panorama width from x=.63.
      const float peaks[9] = float[](.470,.491,.493,.483,.490,.494,.487,.477,.475);
      float sampleX = clamp(4.+uv.x*156./(2172.*.005),0.,7.999);
      int i = int(sampleX);
      float ridgeY = mix(peaks[i],peaks[i+1],fract(sampleX));
      horizon += (ridgeY-orbit.z)*724./156.;
    }
    float edgeSoftness = landscape == 1 && season == 0 ? .046 : landscape == 2 ? .11 : .015;
    float sky = 1.-smoothstep(horizon-edgeSoftness,horizon+edgeSoftness,uv.y);
    float halo = exp(-4.5*r)*(moon ? .14 : .46);
    if (landscape != 1) halo += .38*exp(-28.*r);
    // Thin cloud transmits a diffuse glow even after it hides the disc.
    float glow = sky;
    if (landscape == 1 || landscape == 2)
      glow = 1.-smoothstep(horizon-.10,horizon+.19,uv.y);
    light = (sky*body+(1.-sky*body)*halo*glow)*(1.-smoothstep(.85,1.,d));
    if (landscape == 2 && season == 1 && !moon) {
      float noon = 1.-smoothstep(.04,.25,nightfall);
      vec3 pearl = mix(vec3(1.,.877,.585),vec3(1.,1.,.964),body);
      tint = mix(tint,pearl,noon);
      light *= 1.-.73*noon*(1.-body);
    }
  } else if (kind == 8) {
    // A side view resolves the shaft. Looking into the lens, its shorter
    // projection is lost in the light scattered by the damp air.
    vec2 ray = tileRect.xy;
    vec2 point = uv*vec2(640.,128.);
    float along = dot(point,ray)/dot(ray,ray);
    float spread = 6.+.048*max(0.,along);
    float perp = dot(point,normalize(vec2(ray.y,-ray.x)))/spread;
    float reach = smoothstep(10.,32.,along)*(1.-smoothstep(170.,630.,along));
    float extinction = 1./(1.+max(along,0.)*.0031);
    float haze = .91+.055*sin(.037*point.x+time*.34)+.035*sin(.089*point.x+time*.22);
    float beam = (.54*exp(-2.3*perp*perp)+.19*exp(-.21*perp*perp))
               * reach*extinction*haze*(.78+.22*tileRect.z)
               * smoothstep(.04,.36,abs(ray.x));
    float dist = dot(point,point);
    float lamp = .36*exp(-dist/255.)+(.095+.38*tileRect.w)*exp(-dist/1230.);
    lamp += .16*tileRect.w*exp(-dist/4930.);
    tint = mix(vec3(1.,.87,.63),vec3(1.,.97,.83),tileRect.w);
    float visible = mix(smoothstep(18.,29.,abs(point.x)),1.,smoothstep(-.1,.1,tileRect.z));
    light = (visible*beam+lamp)*(1.-smoothstep(.84,1.,p.y));
  } else if (kind == 9) {
    // Paint a curved stem, then feather the ear with tapered side strokes.
    // Fade the barbs into a single brush stroke below pixel resolution.
    float h = .5*(1.-uv.y);
    float x = uv.x - h*h*(.60*h*h-.11+phase*.66);
    float d = abs(x);
    float aa = max(.025,fwidth(x)*.75);
    float grain = smoothstep(.58,.75,h)*(1.-smoothstep(.77,1.,h));
    float width = .04-.02*h + grain*.055;
    float stem = (1.-smoothstep(width-aa,width+aa,d))*min(1.,width/aa);
    float turn = h-d*(.18+.37*d);
    float barb = 94.*turn + .22*sin(25.*turn);
    float detail = 1.-smoothstep(1.3,4.5,fwidth(barb));
    float marks = .5+.5*cos(barb+1.5*sign(x));
    float fringe = grain*(1.-smoothstep(.015,.20+.095*grain,d));
    float ink = mix(.63,marks,detail);
    vec3 straw = mix(vec3(.53,.58,.25),vec3(1.,.94,.73),.43+.35*phase+.43*grain);
    vec3 blue = mix(vec3(.07,.19,.29),vec3(.61,.81,1.),.23+.20*phase+.40*grain);
    if (season == 2) {
      straw = mix(vec3(.77,.43,.11),vec3(1.,.98,.88),.24+.33*phase+.65*grain);
      fringe = 1.35*grain*(1.-smoothstep(.046,.27+.12*grain,d));
      ink = mix(.78, .23+.77*marks, detail);
      blue = mix(vec3(.21,.24,.35),vec3(.86,.83,.89),.16+.48*grain);
    } else if (season == 3) {
      straw = vec3(.76,.51,.29);
    }
    tint = mix(straw,blue,nightfall);
    light = max(.81*stem,fringe*ink)*smoothstep(.0,.41,h)*(1.-smoothstep(.89,1.,h));
  } else if (kind == 26 || kind == 16) {
    vec2 q = uv*vec2(4.3,1.6)+vec2(.58*phase,.37*sin(phase));
    float cell = density(q);
    float mist = density(q*3.29+vec2(0.,time*.17));
    float mass = .65*cell+.35*mist;
    if (kind == 26) mass = mix(mass,density(q*8.1+vec2(0.,time*.21)),.13);
    float bend = .23*sin(4.8*uv.x+phase)+.1*sin(9.*uv.x-phase);
    float ridge = uv.y+bend+.43*(mass-.5);
    float top = 1.-smoothstep(-.36,.35,ridge+.31*uv.x+.18*(mist-.5));
    vec3 sunlit = mix(vec3(.67,.53,.65),vec3(1.,.975,.82),top);
    vec3 moonlit = mix(vec3(.043,.096,.24),vec3(.58,.78,1.),top);
    tint = mix(sunlit,moonlit,smoothstep(.16,.75,nightfall));
    tint *= mix(vec3(1.),vec3(1.,.76,.67),sin(nightfall*3.14159)*(1.-dawn.x));
    float body = 1.-smoothstep(.1,.98,r);
    if (kind == 16) {
      float thread = exp(-12.*ridge*ridge);
      light = body*(.34+.66*thread)*smoothstep(.12,.7,mass);
    } else {
      float fog = mass+.28*(1.-r)-.69*ridge*ridge;
      light = body*smoothstep(.26,.93,fog);
    }
  } else if (kind == 27) {
    // Break the outline into short glancing highlights. The rotor's own
    // phase keeps them tied to the blades even as the engine speed changes.
    float turn = 6.283185*(.99*uv.x-tileRect.x);
    float d = phase*uv.y+.23*uv.x-.16*cos(turn);
    float tip = max(.085,.65*fwidth(d));
    float trace = exp(-d*d/(tip*tip));
    light = (1.-smoothstep(.08,.98,r))*(.27+.73*smoothstep(-.84,.81,cos(turn)))*
      (.69*trace+.31*exp(-9.*d*d));
    tint = mix(vec3(1.,.95,.85),vec3(.58,.79,1.),smoothstep(.3,.82,nightfall));
  } else if (kind == 17) {
    tint = vec3(.16,.93,.78);
    vec2 st = vec2(.443,.211)+uv*vec2(.206,.211);
    float foot = .31+.047*sin(st.x*15.5-.7)+.012*sin(st.x*48.+1.)+.023*sin(st.x*24.);
    float height = foot-st.y;
    float ray = st.x+.12*(st.y-.3);
    float flow = .5+.5*sin(31.*ray-.56*time+.59*sin(46.*ray+.42*time));
    float glow = smoothstep(-.008,.056,height)*exp(-max(height,0.)*11.);
    light = glow*flow*(.78+.15*sin(212.*ray+.43*time)+.07*cos(399.*ray))*
      (1.-smoothstep(.42,1.,p.x))*(1.-smoothstep(.8,1.,p.y));
  } else if (kind == 10) {
    tint = mix(vec3(.97,.963,.9),vec3(.48,.67,.91),nightfall);
    float wisps = uv.y + .17*sin(6.*uv.x+phase)+.066*sin(13.*uv.x+2.*phase);
    light = exp(-3.*p.x*p.x-4.*wisps*wisps)*(1.-smoothstep(.36,1.,r));
  } else if (kind == 11) {
    tint = mix(vec3(.91,1.,1.),vec3(.38,.72,.99),nightfall);
    float crest = uv.y+.12*sin(7.*uv.x+phase)+.058*sin(21.*uv.x-phase);
    float foam = .56+.23*sin(14.*uv.x+phase)+.18*sin(39.*uv.x-1.1*phase);
    float rim = exp(-18.*crest*crest);
    light = (1.-smoothstep(.19,1.,r))*foam*(.79*rim+.26*exp(-4.*r));
  } else if (kind == 23) {
    // A narrow breaking lip spreads over the foot of the rock. The softer
    // bubbles trail seaward after the lip subsides.
    float u = uv.x;
    float age = fract(phase-.092*u-.068*u*u);
    float run = smoothstep(.04,.39,age);
    float ebb = smoothstep(.39,.98,age);
    float t = tileRect.x+time*1.25;
    float eddy = density(vec2(5.3*u*tileRect.y+tileRect.x,t*.48))-.5;
    float arc = u*tileRect.y+.12*eddy;
    float ripple = .18*eddy+.047*sin(arc*7.+t)+.028*sin(arc*19.-t);
    float edge = uv.y + ripple - (.56-.72*run+.68*ebb);
    float field = .55+.19*sin(17.*arc+3.*uv.y+t)+.14*sin(41.*arc-8.*uv.y-t);
    field += .56*(density(vec2(29.*u-t*.68,7.*edge+tileRect.x))-.5);
    float froth = exp(-58.*edge*edge)*(.30+.91*field);
    float tail = exp(-8.*(edge-.18)*(edge-.18))*(.08+.54*field);
    float envelope = smoothstep(.02,.32,age)*(1.-smoothstep(.39,.85,age));
    light = (froth+tail)*envelope*(1.-smoothstep(.40,1.,p.x))*(1.-smoothstep(.69,1.,p.y));
    tint = mix(vec3(.91,.99,1.),vec3(.34,.64,.86),nightfall);
  } else if (kind == 12) {
    tint = mix(vec3(.88,.98,1.),vec3(1.,.83,.52),smoothstep(.02,.34,nightfall));
    float reflection = phase-.42*uv.x-.32*uv.y;
    float glass = (1.-smoothstep(.66,1.,max(p.x,p.y))) * smoothstep(.05,.19,abs(uv.y+.065*uv.x));
    light = glass*(.76*exp(-6.*reflection*reflection)+.24*exp(-21.*(reflection-.51)*(reflection-.51)));
  } else if (kind == 13) {
    // Subpixel coverage keeps even the small distant flakes from blinking.
    float d = sqrt(r);
    float aa = max(.12+.35*phase,.58*fwidth(d));
    light = (1.-smoothstep(.50-aa,.50+aa,d))*min(1.,.55/aa)*(1.-smoothstep(.78,1.,d));
    tint = mix(vec3(.995,1.,1.),vec3(.76,.88,1.),nightfall);
    tint = mix(tint,vec3(1.,.86,.61),tileRect.x);
  } else if (kind == 14) {
    // A notched leading edge and a folded, pointed base. Turning edge-on
    // changes both the projected width and which face catches the light.
    float cleft = .23*exp(-21.*uv.y*uv.y)*smoothstep(.42,.88,uv.x);
    vec2 local = vec2(uv.x+cleft,(uv.y+.14*phase*uv.x)/(1.+.29*uv.x));
    float d = length(local);
    float aa = max(.055,.54*fwidth(d));
    light = (1.-smoothstep(.71-aa,.71+aa,d))*min(1.,.69/aa)*(1.-smoothstep(.82,1.,d));
    float gleam = smoothstep(-1.,1.,phase-.6*uv.y+.27*uv.x);
    tint = mix(vec3(.95,.49,.63),vec3(1.,.95,.95),gleam);
    tint *= mix(vec3(1.),vec3(.72,.68,.97),nightfall);
  } else if (kind == 15) {
    tint = mix(vec3(.93,.99,1.),vec3(.69,.88,1.),nightfall);
    float crystal = exp(-31.*r)+.41*exp(-13.*min(p.x,p.y))*(1.-smoothstep(.0,.88,r));
    light = mix(crystal,.58*exp(-9.*r),phase);
  } else if (kind == 0) {
    light = exp(-4.*r)*(1.-smoothstep(.7,1.,r));
  } else if (kind == 1) {
    tint = nightfall >= .5 ? vec3(.53,.67,.98) : vec3(1.,.99,.88);
    float wisp = uv.y + .18*sin(8.*uv.x+phase)+.09*sin(24.*uv.x);
    light = (1.-smoothstep(.05,1.,r)) * (.6*exp(-9.*wisp*wisp)+.35*exp(-80.*pow(abs(wisp-.46),2.)));
  } else if (kind == 4) {
    // Tapered wings bend at the wrist during the downstroke.
    tint = vec3(.06,.21,.29);
    float wing = .21 - phase*p.x*.83 - .28*sin(3.14*p.x);
    float width = .16*(1.-p.x)+.012;
    float aa = max(.025,fwidth(uv.y)*.52);
    light = 1.-smoothstep(width,width+aa,abs(uv.y-wing));
  } else if (kind == 5) {
    float trail = (1.-uv.x)*.5;
    light = (exp(-23.*p.y)+.25*exp(-4.*p.y))*trail*trail;
  } else {
    float core = exp(-48.*r);
    float rays = exp(-22.*min(p.x,p.y)) * (1.-smoothstep(0.,.92,r));
    if (kind == 2) {
      // Fragmented horizontal glints, elongated on shallow wave slopes.
      float wave = uv.y+.075*sin(6.*uv.x+phase+time)+.058*sin(16.*uv.x-.91*time);
      float facet = .54+.28*sin(11.*uv.x+1.44*time+phase)+.17*sin(27.*uv.x+phase-time);
      float width = max(.14,.68*fwidth(wave));
      float stripe = exp(-wave*wave/(width*width));
      float tip = exp(-34.*uv.x*uv.x-3.*uv.y*uv.y);
      tint = mix(vec3(1.,.985,.84),vec3(.64,.83,1.),nightfall);
      tint = mix(tint,vec3(1.,.64,.35),sin(nightfall*3.14159)*.72*(1.-dawn.x));
      light = (1.-smoothstep(.28,1.,r))*(stripe*facet+.28*tip+.11*exp(-4.*r));
    } else if (kind == 3) {
      light = core + .28*exp(-4.*r);
    } else {
      tint = vec3(1.,.94,.78);
      light = core + .63*rays;
    }
  }
  float alpha = min(1.,light*opacity);
  color = vec4(tint*alpha,alpha);
}
