#version 300 es
precision highp float;
uniform float time;
uniform float nightfall;
uniform vec2 dawn;
uniform vec3 camera;
uniform highp int renderPass;
uniform bool airborne;
uniform bool bakedSun;
uniform bool study;
uniform highp int landscape;
uniform highp int season;
uniform vec3 orbit;
out vec3 texCoord;
out vec2 uv;
flat out int kind;
flat out float opacity;
flat out float phase;
flat out vec4 tileRect;

// World coordinates are pixels in the original panorama, with +y down.
const vec2 art = vec2(2172.,724.);
float rand(float n) {
  return fract(52.982 * fract(n * .06711 + n*n * .005837));
}
float pulse(float t) { return .5 + .5*sin(t); }

// Inverse distance from the camera, with each foreground subject on a rigid plane.
float relief(vec2 p) {
  vec2 st = p / art;
  if (landscape == 1) {
    // The near pole reaches up into clear sky. Its foot and crossarm must
    // translate together. Keep the cloud in front of the setting sun far away.
    float bank = smoothstep(.606,.75,st.x)*smoothstep(.23,.49,st.y);
    bank = mix(bank,1.,smoothstep(.79,.915,st.x));
    return .05 + .84*bank + .10*smoothstep(.73,1.,st.y);
  }
  if (landscape == 2) {
    // Hold the craft on a single plane, well in front of the cloud bank.
    float ship = smoothstep(.64,.67,st.x)*(1.-smoothstep(.79,.94,st.y));
    return mix(.05+.18*smoothstep(.65,1.,st.y),.89,ship);
  }
  if (landscape == 3) {
    // Keep the lantern, gallery and tower at the same depth as their plinth.
    float cliff = smoothstep(.64,.75,st.x)*smoothstep(.05,.19,st.y);
    return .04 + .68*cliff + .26*smoothstep(.60,1.,st.y);
  }
  // The hiker and the crag move together above the sloping forest.
  float crag = smoothstep(.67,.77,st.x)*smoothstep(.41,.57,st.y);
  float forest = .045+.31*smoothstep(.48,1.,st.y);
  return mix(forest, .94, crag);
}

// Back-project the illustration from its neutral viewpoint. Translate the
// camera in world space, then yaw and pitch before the perspective divide.
vec4 project(vec2 pixel, float proximity) {
  const float focal = 1800.;
  float distanceZ = 1. / proximity;
  vec3 ray = vec3((pixel - art*.5)/focal, 1.) * distanceZ;
  ray.xy -= camera.xy*vec2(32.,10.)/focal;
  vec2 angles = camera.xy * vec2(.0045,.0016);
  vec2 c = cos(angles), s = sin(angles);
  ray.xz = mat2(c.x,s.x,-s.x,c.x)*ray.xz;
  ray.yz = mat2(c.y,s.y,-s.y,c.y)*ray.yz;
  float zoom = 1. + .052*camera.z;
  return vec4(ray.xy * vec2(2.,-2.) * focal * zoom / art, 0., ray.z);
}

// The hull, the propeller bearing and all three lights share one rigid pose.
// The heavy gondola lags the envelope as the airship rises in an updraft.
vec2 fly(vec2 point) {
  if (!airborne) return point;
  float pitch = .009*sin(.81*time-.78) + .003*sin(1.41*time);
  vec2 pivot = vec2(.777,.388)*art;
  vec2 drift = vec2(3.2*sin(.44*time), 5.8*sin(.81*time)+1.5*sin(1.41*time));
  float c = cos(pitch), s = sin(pitch);
  return pivot + drift + mat2(c,s,-s,c)*(point-pivot);
}

float bladePasses() { return 3.13*time+.086*sin(1.4*time); }

// All crop rectangles are in the 2700 x 900 Blender camera's pixel space.
void flightLayer() {
  int part = gl_InstanceID;
  kind = -2 - part;
  vec2 corner = .5*(uv+1.);
  vec2 src = vec2(1776.,96.);
  vec2 size = vec2(736.,656.);
  vec2 tile = vec2(0.);
  if (part == 2) {
    src = vec2(2252.,548.);
    size = vec2(84.,144.);
    // The four blades repeat every quarter turn. Ease the engine speed
    // without ever reversing, including across the last-to-first frame.
    phase = 96.*fract(bladePasses());
  } else if (part == 3) {
    src = vec2(1620.,520.);
    size = vec2(100.);
    tile = vec2(1344.,0.);
    phase = 24.*fract(.39*time+.048*sin(.85*time));
  } else if (part == 4) {
    src = vec2(1378.,580.);
    size = vec2(76.);
    tile = vec2(1344.,100.);
    phase = 24.*fract(.285*time+.036*sin(.85*time-1.3));
  } else if (part >= 5) {
    // The upper pennant gets the wind first, the bow is partly sheltered.
    src = part == 5 ? vec2(1816.,470.) : vec2(2096.,138.);
    size = vec2(80.,52.);
    tile = vec2(part == 5 ? 0. : 80.,0.);
    phase = 24.*fract(time*(part == 5 ? .71 : .93)+.064*sin(1.83*time));
  }
  vec2 st = (src + size*corner) / vec2(2700.,900.);
  vec2 pos = st*art;
  bool mill = part == 3 || part == 4;
  if (part != 0 && !mill) pos = fly(pos);
  // Keep the plate's feathered edge flush with the hull's original plane.
  float z = mill ? relief(pos) : .89;
  gl_Position = project(pos,z);
  texCoord = vec3(st,1.);
  tileRect = vec4(tile,size);
}

// Western edge of the basalt steps, from the far head to the low skerries.
// The narrowest inlet lies just beyond the isolated rock in the foreground.
float shoreline(float y) {
  float far = mix(.706,.674,smoothstep(.607,.661,y));
  float near = mix(far,.635,smoothstep(.648,.756,y));
  near = mix(near,.574,smoothstep(.753,.86,y));
  return mix(near,.709,smoothstep(.863,.953,y));
}

// The sky uses more instances after dark. Number the foreground separately
// so that dusk cannot restart a fall, re-seed it or change its depth.
void weather(int index) {
  float i = float(index + (landscape-1)*72);
  float a = rand(i+17.), b = rand(i+47.), c = rand(i+31.);
  float seed = 6.283*a;
  vec2 center, radius;
  float proximity, angle;
  if (season == 3) {
    kind = 13;
    // Depth scales the flake, its apparent velocity and camera displacement
    // together. The softest flakes pass just in front of the focal plane.
    float z = .33 + 1.08*b*b;
    float age = fract(c + time*z*(.072+.032*a));
    float wind = time*.58 + 2.*a;
    // Leave the frame along the wind direction. Only recycle beyond the
    // lower edge, so a gust cannot pop a flake across the right margin.
    center = vec2(art.x*a+302.*(age-.46), -32.+age*788.);
    center.x += z*(24.*sin(wind)+10.*sin(time*1.24+seed));
    center.y += 5.*z*sin(wind*1.78+seed);
    proximity = z;
    angle = -.31 + .14*sin(wind);
    phase = smoothstep(.81,1.42,z);
    radius = (1.9+4.1*z+1.7*phase)*vec2(.95,1.05);
    opacity = (.56+.33*b-.36*phase)*mix(1.,.65,nightfall);
    // Keep the left margin clear, and let distant flurries settle earlier.
    opacity *= smoothstep(260.,980.,center.x)*smoothstep(.04,.16,age);
    opacity *= 1.-smoothstep(.44+.45*z,.69+.39*z,age);
    if (landscape == 3) opacity *= .22+.65*smoothstep(1100.,1650.,center.x);
    if (landscape == 4) opacity *= .82;
    // A brief pool of warm light as a flake passes the train's headlamp.
    vec2 d = (center-vec2(1838.,408.))/vec2(99.,64.);
    tileRect.x = landscape == 1 ? exp(-dot(d,d))*smoothstep(.14,.61,nightfall) : 0.;
  } else if (landscape == 1) {
    kind = 14;
    // Eight petals peel away from the branch above the carriage; the other
    // four drift out of the more distant cherry trees on the bend.
    bool nearTree = index < 8;
    float age = fract(c+time*(.061+.026*b));
    float fall = min(1.,age*1.41);
    float gust = time*.81+seed;
    float roll = time*(1.65+1.25*c)+seed+.67*sin(gust);
    vec2 start = nearTree ? vec2(1820.+298.*a, 212.-158.*a) : vec2(1325.+335.*a,512.-113.*a);
    vec2 drift = nearTree ? vec2(-221.-282.*b,460.+135.*c) : vec2(-123.-130.*b,148.+46.*c);
    center = start+fall*drift + vec2(29.*sin(gust)+9.*cos(roll),8.*cos(gust)+4.*sin(roll));
    proximity = nearTree ? .91+.33*b : .47+.32*a;
    angle = .96*sin(roll*.64)+.71*cos(gust)+.35;
    phase = cos(roll);
    radius = (nearTree ? 6.3+4.1*b : 4.1+1.9*b)*vec2(1.,.18+.57*abs(phase));
    opacity = smoothstep(.01,.12,age)*(1.-smoothstep(.52,.71,age));
    opacity *= (nearTree ? .94 : .73)*mix(1.,.66,nightfall);
  } else {
    // Occasional sunlit pollen close to the cliff, below the open sky.
    kind = 3;
    float age = fract(c + time*(.08+.03*b));
    center = vec2(1350.+691.*a+75.*age,635.+84.*b-92.*age+9.*sin(seed+time));
    proximity = .56+.7*b;
    angle = 0.;
    radius = vec2(8.+9.*b);
    opacity = .56*sin(3.14159*age)*pulse(time*1.6+seed)*(1.-nightfall);
  }
  vec2 pos = center + mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*(uv*radius);
  gl_Position = project(pos, proximity);
}

void main() {
  if (renderPass == 1) {
    // Each triangle strip is one row of the landscape mesh.
    vec2 grid = vec2(gl_VertexID >> 1, gl_InstanceID + (gl_VertexID & 1));
    vec2 st = grid/vec2(216.,72.);
    float zInv = relief(st*art);
    texCoord = vec3(st, 1.) / zInv;
    gl_Position = project(st*art, zInv);
    kind = -1;
    return;
  }
  bool dark = nightfall >= .5;
  float proximity = .04;
  int id = gl_InstanceID;
  float n = float(id);
  float a = rand(n+3.), b = rand(n+84.), c = rand(n+15.);
  uv = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.;
  if (renderPass == 2) {
    flightLayer();
    return;
  }
  int firstWeather = dark ? 194 : 89;
  if (id >= firstWeather) {
    int index = id - firstWeather;
    if (!study && landscape != 2 && ((season == 1 && index < 12) || (season == 3 && index < 72)))
      weather(index);
    else
      gl_Position = vec4(2.,2.,0.,1.);
    return;
  }
  vec2 center, radius;
  float angle = 0.;
  phase = a*6.283;
  if (id == 0) {
    // These skies are blank. Use a separate celestial disc so it
    // can disappear below each local horizon without painting over the art.
    kind = 7;
    float travel = 1.-smoothstep(0.,.5,abs(nightfall-.5));
    if (landscape == 3) {
      // In the morning, ease at the top of the arc, not under the water.
      // The moon disappears at .543 and the solar limb clears the sea at .457.
      float arc = 1.-abs(2.*nightfall-1.);
      travel = mix(travel,arc*arc,dawn.x);
    }
    center = orbit.xy*art;
    float low = orbit.z*art.y+52.;
    // The summer cloud clips the setting sun higher than the winter trees.
    // At the dusk stop, place its centre just above each painted skyline.
    if (landscape == 1 && season > 0)
      low = season == 1 ? 592. : season == 2 ? 616. : 646.;
    center.y = mix(center.y,low,travel);
    radius = vec2(156.);
    phase = (orbit.z*art.y-center.y)/radius.y;
    opacity = bakedSun ? 0. : 1.-smoothstep(.87,1.,travel);
  } else if (id < 8) {
    kind = 1;
    float progress = fract(a + time * (.006 + .004*b));
    center = vec2(860. + progress*1450., 160. + 138.*c);
    proximity = .12;
    radius = vec2(144.+a*134., 11.+b*14.);
    angle = -.14;
    opacity = smoothstep(0.,.18,min(progress,1.-progress)) * (dark ? .13 : .38);
  } else if (id == 8 && landscape == 3) {
    kind = 8;
    center = vec2(.79,.271)*art;
    proximity = relief(center);
    radius = vec2(640.,128.);
    // Project a level sweep onto the sky.
    phase = time*.55+.58;
    tileRect.xy = vec2(-sin(phase),-.087*cos(phase));
    tileRect.z = cos(phase);
    tileRect.w = pow(max(0.,tileRect.z),32.);
    opacity = study ? smoothstep(.46,.88,nightfall) : smoothstep(.14,.38,nightfall);
    opacity *= mix(1.,smoothstep(.35,.54,nightfall),dawn.x);
  } else if (id < 11 && landscape == 2) {
    // Projected positions of the lamps on the bow, stern and cabin.
    const vec2 lamps[3] = vec2[](
      vec2(.70890,.59475), vec2(.83633,.62278), vec2(.80210,.64199)
    );
    kind = 0;
    center = fly(lamps[id-8]*art);
    proximity = relief(center);
    radius = id == 10 ? vec2(75.,32.) : vec2(23.);
    opacity = smoothstep(.15,.39,nightfall)*(.18+.055*pulse(time*1.9+phase));
  } else if (id < 47 && landscape == 2) {
    // Two cloud decks pass under the keel at different distances. Only the
    // nearest upper ridges brush the hull as the ship sinks into the mist.
    if (id < 19) {
      kind = 26;
      bool nearDeck = id >= 15;
      float age = fract(.25*(n-11.) + .13*b + time*(nearDeck ? .023 : .009));
      float depth = nearDeck ? .86+.14*c : .17+.11*c;
      float lift = 12.*sin(.23*time+phase);
      center = vec2(1070.+1450.*age,529.+111.*depth+lift+53.*b);
      radius = vec2(164.+98.*c,55.+34.*b)*(1.+.17*depth);
      proximity = depth;
      opacity = (.26+.36*depth)*smoothstep(0.,.19,min(age,1.-age));
      angle = .13*(c-.5);
      phase += .21*time;
    } else {
      kind = 3;
      center = vec2(1120.+a*1010.,540.+b*130.-22.*sin(time*.55+phase));
      radius = vec2(7.+b*7.);
      opacity = .40*pow(pulse(time+phase),3.);
      if (season == 3) {
        // Ice crystals catch the light for a small fraction of each turn.
        kind = 15;
        proximity = .14+.72*b;
        center += vec2(27.*sin(.27*time+phase),-63.*b+11.*cos(.41*time+phase));
        angle = phase+.29*time;
        opacity = .48*pow(pulse(time*(.8+.5*c)+phase),6.);
        phase = smoothstep(.67,1.,b);
      }
    }
  } else if (id < 47 && landscape == 4) {
    // The river is parametrised by depth. Narrow highlights at tight bends
    // so the glints stay within both banks as they drift downstream.
    kind = 2;
    float flow = fract(a + time*(.009+.002*c));
    float y = .636 + .27*flow;
    float v = (1.01-y)/.428;
    float bend = 18.*v-.54;
    float x = .555+.137*v+(.052-.041*v)*sin(bend)+.0021*sin(37.*v);
    float slope = .137-.041*sin(bend)+18.*(.052-.041*v)*cos(bend)+.0777*cos(37.*v);
    float spread = 1./(1.+2.1*abs(slope));
    center = vec2(x,y)*art+vec2((b-.5)*7.+sin(phase+time),0.);
    proximity = relief(center);
    radius = vec2(6.+spread*(5.+10.*b),1.8+1.9*c);
    opacity = (.36+.19*spread)*pow(pulse(time*(1.4+c*1.8)+phase),2.)
              * smoothstep(0.,.11,min(flow,1.-flow));
  } else if (id < 47) {
    // Rows of small facets pick up the sun or moon. The nearest crests
    // spread apart in projection. Keep them in open water even at full yaw.
    kind = 2;
    float swell = time*(.94+c*.53)+b*13.;
    float depth = b*(.55+.45*b);
    if (landscape == 3) {
      float y = .602+.230*depth;
      float x = orbit.x+(a-.5)*(.036+.074*depth);
      float edge = shoreline(y)-.022;
      center = vec2(min(x,edge-.025*c),y)*art;
      opacity = mix(.57,.37,nightfall)*smoothstep(.0,.05,b);
      opacity *= mix(1.,smoothstep(.035,.16,abs(nightfall-.5)),dawn.x);
    } else {
      float x = id < 17 ? 70.+430.*a : 600.+397.*a;
      center = vec2(x,540.+depth*105.);
      opacity = mix(.71,.47,nightfall);
    }
    center += vec2((3.+4.*depth)*sin(swell*.75+phase),(.6+2.1*depth)*sin(swell));
    proximity = relief(center);
    radius = vec2(11.+(14.+c*22.)*depth,2.5+3.4*depth);
    opacity *= .19+.81*pow(pulse(swell+phase+1.3*sin(time*.83+phase)),2.);
  } else if (landscape == 1 && id < 53) {
    // One travelling reflection, cropped to each pane of the painted carriage.
    float pane = n-47.;
    kind = 12;
    // Both exposures now share the painted jambs. The autumn carriage
    // sits three pixels further down the track.
    const float panes[6] = float[](1645.5,1662.,1681.,1700.,1719.5,1738.5);
    float x = panes[id-47] + (season == 2 ? 3. : 0.);
    center = vec2(x,478.8-.16*(x-1645.)-(season == 1 ? .7 : 0.));
    proximity = relief(center);
    radius = vec2(min(4.2+.76*pane,6.1),12.9+.51*pane);
    phase = mod(time,10.5)*3.65 - .063*(x-1645.) - 2.6;
    opacity = mix(.51,.14,smoothstep(.12,.50,nightfall));
  } else if (landscape == 1 && id < 55) {
    // Headlamp spill follows the polished top edge of the near rail.
    kind = 0;
    float power = .69+.10*sin(1.72*time)+.035*sin(4.13*time);
    float x = 1938.+42.*sin(.92*time)+12.*sin(2.2*time);
    center = id == 53 ? vec2(1837.,410.) : vec2(x,584.+.125*(x-1855.));
    proximity = relief(center);
    radius = id == 53 ? vec2(54.) : vec2(84.,5.);
    angle = id == 53 ? 0. : .124;
    opacity = power * smoothstep(.16,.40,nightfall)*.62;
  } else if (landscape == 1 && id < 84) {
    // Root the seed heads below the track. A gust reaches neighbouring
    // stalks a moment later, with the tallest tips bending farthest.
    kind = 9;
    bool bank = id >= 76;
    vec2 root = bank ? vec2(1894.+a*136.,568.+c*14.+a*14.)
                     : vec2(1080.+a*570.,717.+c*44.-a*32.);
    float height = (77.+68.*b)*(bank ? .45 : 1.);
    if (season == 2) {
      // Follow the three clumps of silver grass on the autumn bank.
      root = id < 63 ? vec2(765.+456.*a,727.+21.*c)
                     : id < 78 ? vec2(1190.+422.*a,715.+36.*c)
                               : vec2(1540.+345.*a,742.+18.*c);
      height = 99.+78.*b;
    }
    float wind = time*1.64-root.x*.010;
    if (season == 2) wind = time*1.25-root.x*.008+.37*sin(time*.56);
    float gust = .13*sin(wind)+.07*sin(1.53*wind+.7)+.033*sin(time*4.+phase);
    angle = .43+.18*b+.16*c+gust*(.4+.43*b);
    if (season == 2) angle += .11+.35*gust;
    radius = vec2(.165,.5)*height;
    center = root + vec2(sin(angle),-cos(angle))*radius.y;
    proximity = relief(root);
    opacity = .54+.32*c;
    // Only a few short, dried stems protrude through the first snowfall.
    if (season == 3) opacity *= !bank && id%3 == 0 ? .34 : 0.;
    phase = gust*(.46+b);
  } else if (landscape == 2 && id < 68) {
    // A short arc of condensation escapes the tip path. The slipstream
    // contracts at first and entrains slower mist as it spreads downstream.
    float age = fract((n-47.)/19. + time*(.32+.047*c));
    float side = mod(n,2.)*2.-1.;
    float damp = .34+.66*smoothstep(-.72,.83,sin(1.06*time)+.5*sin(.62*time));
    vec2 hub = vec2(.84963,.68889)*art;
    proximity = .89;
    if (id >= 66) {
      kind = 27;
      center = fly(hub+vec2(46.,side*31.));
      radius = vec2(55.,20.);
      opacity = airborne ? .33*damp : 0.;
      phase = side;
      tileRect.x = fract(bladePasses());
    } else {
      kind = 16;
      float d = phase+6.*age;
      float width = 36.-9.*smoothstep(0.,.28,age)+age*age*(20.+45.*b);
      float x = 28.+(259.+46.*c)*age*(1.38-.38*age);
      float y = side*width + age*(22.*sin(d)+8.);
      center = fly(hub+vec2(x,y));
      angle = side*(age*.35-.08)+age*.31*cos(d);
      float fade = smoothstep(.0,.22,age)*(1.-smoothstep(.51,1.,age));
      radius = vec2(18.+age*78.,5.+age*31.);
      opacity = airborne ? (.19+.19*b)*fade*mix(damp,1.,age) : 0.;
      phase += 4.6*age;
    }
  } else if (landscape == 2 && season == 3 && id == 68) {
    // A passing pulse along the painted green curtain. No image displacement.
    kind = 17;
    proximity = .05;
    center = vec2(.443,.211)*art;
    radius = vec2(.206,.211)*art;
    opacity = .123*smoothstep(.61,1.,nightfall);
  } else if (landscape == 3 && id < 61) {
    // Wood smoke rises above the western chimney before the sea wind catches it.
    kind = 10;
    float age = fract((n-47.)/14.+time*.225);
    float wind = time*1.2 - age*3.4;
    vec2 chimney = vec2(.83482,.4833)*art;
    center = chimney + vec2(86.*age*age+age*9.*sin(wind),-85.*age+age*6.*sin(2.*wind));
    proximity = relief(chimney);
    radius = vec2(6.+age*31.,10.+age*19.);
    angle = .17+age*.88;
    opacity = (.18+.12*nightfall)*(1.-age)*smoothstep(0.,.09,age);
  } else if (landscape == 3 && id < 72) {
    // Break the swell in open water, before the outer reef. The shore wash
    // below continues on a shorter time scale in the shallows.
    kind = 11;
    float age = fract(a+time*(.168+.031*c));
    float depth = (n-61.+b)/11.;
    float y = .715+.26*depth;
    float x = mix(.368,.47+.083*b,age);
    center = vec2(x,y+.016*age)*art;
    proximity = relief(center);
    radius = vec2((17.+depth*27.)*(.65+age),3.+depth*5.);
    angle = -.09+.085*sin(phase);
    opacity = smoothstep(.08,.55,age)*(1.-smoothstep(.60,.87,age))*(.17+.29*c);
    phase += time*1.35;
  } else if (landscape == 3 && id < 84) {
    // Waterline segments in the 2700 x 900 plate. Length and slope follow
    // each outcrop, so a crest can split and drain on either side of it.
    const vec4 shelf[12] = vec4[](
      vec4(1334.,784.,48., .03), vec4(1422.,810.,53., .075),
      vec4(1480.,805.,56.,-.08), vec4(1567.,787.,47., .05),
      vec4(1649.,784.,49., .08), vec4(1709.,782.,45.,-.07),
      vec4(1652.,825.,48., .09), vec4(1717.,831.,73.,-.025),
      vec4(1795.,831.,51.,-.09), vec4(1868.,816.,46.,-.025),
      vec4(1967.,875.,69., .09), vec4(1939.,809.,42., .085)
    );
    kind = 23;
    vec4 reach = shelf[id-72];
    center = reach.xy*art/vec2(2700.,900.);
    angle = reach.w;
    proximity = relief(center);
    radius = vec2(reach.z,13.+b*7.);
    // The same swell meets consecutive faces with a small delay. Two
    // periods beat against one another to vary the strength of each run-up.
    float cycle = time*.207 - reach.x*.0034 - reach.y*.008;
    phase = fract(cycle+.063*sin(time*.85+reach.y*.04));
    tileRect.xy = vec2(a*6.283,.76+.52*c);
    opacity = (.57+.36*pulse(time*1.03-reach.x*.014))*mix(.86,.48,nightfall);
    opacity *= mix(.81,1.,smoothstep(785.,838.,reach.y));
  } else if (landscape == 4 && id < 49) {
    // The hand lamp and the warm spill on the rock below share a flame.
    kind = 0;
    center = (id == 47 ? vec2(.78008,.70517) : vec2(.773,.749))*art;
    proximity = relief(center);
    radius = id == 47 ? vec2(38.) : vec2(42.,10.);
    angle = id == 47 ? 0. : -.3;
    float flame = .24+.14*pulse(time*3.5+sin(time*1.39))+.046*pulse(time*7.7);
    opacity = smoothstep(.13,.42,nightfall)*flame*(id == 47 ? 1. : .65);
  } else if (landscape == 4 && id < 61) {
    // Two banks of valley mist at different distances pass behind the ledge.
    kind = 10;
    float nearBank = step(55.,n);
    float age = fract(a+time*(.018+.012*nearBank));
    center = vec2(1470.-age*580.,422.+nearBank*119.+72.*b+6.*sin(time*.49+phase));
    proximity = .13+.18*nearBank;
    radius = vec2(149.+c*100.,18.+b*38.);
    angle = -.12+.18*b;
    phase += time*.49;
    opacity = .20*smoothstep(0.,.24,min(age,1.-age));
  } else if (id < 84) {
    // Backlit motes at different depths drift past the lens.
    kind = 3;
    float z = .6+1.8*b;
    float life = fract(c + time*.078/z);
    center = vec2(1020.+1120.*a, 510.+240.*c);
    center += vec2(life*100.+12.*sin(time+phase), -life*126.+8.*cos(time*1.4+phase))/z;
    proximity = 1.1/z;
    radius = vec2(13./z);
    opacity = sin(life*3.14159) * (.46 + .44*pulse(time*2.+phase));
  } else if (!dark) {
    // A flock glides towards the viewer. Perspective scales the formation and wings.
    kind = 4;
    float flight = fract(time/18.+.38);
    float z = 1.42 - flight*.74;
    float rank = n-84.;
    float side = (id%2 == 0) ? 1. : -1.;
    float beat = time*(4.+b) + phase;
    float glide = smoothstep(-.3,.55,sin(time*1.5+phase));
    phase = mix(.44,sin(beat),glide);
    vec2 flightPath = vec2(570.-850.*flight, 34.*cos(flight*6.28));
    vec2 offset = vec2(rank*23.,side*rank*9.+sin(beat)*glide*1.7);
    center = vec2(1490.,219.) + (flightPath+offset)/z;
    proximity = .3/z;
    radius = vec2(16.,10.)/z;
    angle = -.16 + .17*sin(time*.9+rank*.7);
    opacity = smoothstep(0.,.12,min(flight,1.-flight))*smoothstep(1220.,1340.,center.x)*.85;
  } else if (id == 84) {
    kind = 5;
    float t = mod(time+1., 9.);
    float pass = floor((time+1.)/9.);
    center = vec2(1615.+rand(pass)*410.-t*310., 77.+t*104.);
    angle = -.324;
    radius = vec2(137.,8.);
    opacity = smoothstep(.1,.6,t)*(1.-smoothstep(1.45,2.1,t));
  } else {
    kind = 6;
    center = vec2(art.x*a, 52.+b*248.);
    radius = vec2(4.+c*10.);
    opacity = (.14+.83*pow(pulse(time*(1.+b*1.6)+phase),3.)) * (.25+.75*smoothstep(510.,950.,center.x));
  }
  if (kind == 1) opacity *= abs(1.-2.*nightfall);
  if (kind == 4) {
    float departure = landscape == 2 || landscape == 4 ? .24 : .46;
    opacity *= 1.-smoothstep(.1,departure,nightfall);
  }
  if (kind == 5 || kind == 6) opacity *= smoothstep(.51,.85,nightfall);
  // Keep stars and distant birds behind the balloon, tower and stacked clouds.
  float edge = landscape == 1 ? 1440. : landscape == 2 ? 1460. : 1660.;
  if (kind == 4 || kind == 5) {
    center.x -= 460.;
    opacity *= (1.-smoothstep(edge-125.,edge,center.x))*smoothstep(1060.,1210.,center.x);
  }
  if (kind == 6 || kind == 1) opacity *= 1.-smoothstep(edge-110.,edge,center.x);
  if (kind == 3) opacity *= .63;
  if (landscape == 2) {
    if (kind == 3 || kind == 6) opacity *= .38;
    if (kind == 4) { center.y -= 45.; radius *= .68; }
  }
  if (landscape == 3) {
    if (kind == 1 || kind == 5 || kind == 6) opacity *= .36;
    if (kind == 3) opacity = 0.;
    if (kind == 4) radius *= .69;
  }
  if (landscape == 4) {
    if (kind == 1 || kind == 6) opacity *= 1.-smoothstep(184.,238.,center.y);
    if (kind == 4) {
      center.y -= 62.;
      radius *= .62;
    }
    if (kind == 3) opacity *= .32;
  }
  vec2 pos = center + mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*(uv*radius);
  gl_Position = project(pos, proximity);
}
