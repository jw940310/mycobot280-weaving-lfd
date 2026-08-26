// 듀얼 소켓 조인트 — FARO US 7,032,321 의 external skeletal component
//
// 특허의 요점은 소켓 두 개가 90° 로 만나는 골격 부품 하나가 카트리지 두 개의
// *하우징* 을 함께 문다는 것이다. 그러면 그 부품이 두 관절의 고정자가 되고
// 튜브는 양 끝에서 카트리지 *샤프트* 에 물린다. 정밀 가공면이 전부 카트리지
// 안으로 들어가므로 골격 부품은 강성만 담당한다.
//
// 우리 체인의 짝짓기 (FARO 2-2-2 + 손목 롤 = 2-2-3):
//   S1 어깨   = J1 요(Z)  + J2 피치(Y)   ← 카운터밸런스도 여기 (특허 short joint 18)
//   S2 팔꿈치 = J3 롤(Z)  + J4 피치(Y)
//   S3 손목   = J5 롤(Z)  + J6 피치(Y)
//   S4 손목출력 = J6 샤프트 + J7 롤(Z) 소켓
//
// 롤 관절을 튜브 원단(먼 쪽)으로 옮긴 것이 원래 설계와 다른 점인데, 롤 축
// 방향 평행이동은 그 축 회전과 교환되므로 순기구학은 한 자도 바뀌지 않는다.
// 그래야 롤 카트리지가 피치 카트리지와 소켓을 공유할 수 있다.
include <cartridge.scad>
include <counterbalance.scad>

// 카트리지가 앉을 구멍 — 하우징 OD + 접착 여유. 원점은 하우징 아래면.
module socket_bore(s, thru=0) {
  c = cart(s);
  translate([0,0,-0.01]) cylinder(h=c[1]+0.02, d=c[0]+2*FIT);
  translate([0,0,-c[10]]) cylinder(h=c[10]+0.01, d=c[9]+2*FIT);   // 플랜지 좌면
  translate([0,0,c[1]-0.01]) cylinder(h=(thru?thru:1)+0.02, d=c[0]-16);
  for (i=[0:5]) rotate([0,0,60*i+30])
    translate([(c[0]+c[9])/4, 0, -c[10]-13]) cylinder(h=15, d=4.2);
}

// 롤(Z) 소켓 + 피치(Y) 소켓을 허리로 잇는 골격.
//   h    = 두 축 사이 거리
//   up   = 롤 카트리지가 +Z 로 서는가 (어깨) / −Z 로 매달리는가 (팔꿈치·손목)
//   wall = 소켓 살 두께
module dual_socket(sa, sb, h, up=false, wall=9, inv=false, sb_ext=0, sb_bore=0) {
  ca = cart(sa); cb = cart(sb);
  za = up ? 0 : -ca[1];                      // 롤 하우징 아래면 z
  nk1 = ca[0]*0.74; nk2 = cb[0]*0.80;        // 허리 — 베이스에서 프로브로 좁아진다
  difference() {
    union() {
      translate([0,0,za-(inv?0:ca[10])])
        cylinder(h=ca[1]+ca[10], d=ca[0]+2*wall);
      // sb_ext > 0 이면 피치 보스를 +Y 로 늘려 카운터밸런스 스프링을 감싼다.
      // 특허도 스프링을 힌지 관절 *안* 에 넣는다 — 밖에 달면 다음 축이 돌 때 친다.
      // 챔버 보어가 하우징보다 굵으면 그 구간에서 보스도 한 단 굵어진다.
      translate([0,0,h]) rotate([-90,0,0]) {
        translate([0,0,-cb[1]/2]) cylinder(h=cb[1], d=cb[0]+2*wall);
        // 챔버 배럴은 껍데기다 — 스프링 토크는 아버 → 요크로 가고, 고정측
        // 반력은 챔버 *턱* 에 볼트로 앉은 조정 플레이트가 받는다. 배럴이
        // 받는 것은 커버뿐이라 살을 wall 그대로 두면 J2 에서만 알루미늄이
        // 1.27 kg 이다. 배럴은 얇게, 커버 볼트가 물리는 입구만 칼라로 남긴다.
        if (sb_ext > 0) translate([0,0,cb[1]/2]) {
          sw = max(6, wall-4);
          dch = max(cb[0], sb_bore);
          cylinder(h=sb_ext-14, d=dch+2*sw);
          translate([0,0,sb_ext-14]) cylinder(h=14, d=dch+2*wall);
        }
      }
      hull() {                                // 허리
        translate([0,0,up ? ca[1]*0.5 : 0]) cylinder(h=1, d=nk1);
        translate([0,0,h]) rotate([-90,0,0])
          translate([0,0,-cb[1]*0.34]) cylinder(h=cb[1]*0.68, d=nk2);
      }
    }
    if (inv) translate([0,0,za+ca[1]]) mirror([0,0,1]) socket_bore(sa);
    else     translate([0,0,za]) socket_bore(sa);
    translate([0,0,h]) rotate([-90,0,0])
      translate([0,0,-cb[1]/2]) socket_bore(sb, cb[1]);
    if (sb_ext > 0) {
      // 스프링 챔버는 **관통** 이다. 머신드 코일은 축 방향으로 밀어 넣는
      // 물건이라 막힌 보어에는 들어가지 않는다. 끝은 커버(G8/G9)가 막는다.
      bore = max(cb[0]-4, sb_bore);
      translate([0,0,h]) rotate([-90,0,0]) translate([0,0,cb[1]/2-0.01])
        cylinder(h=sb_ext+0.02, d=bore);
      // 커버 체결 · 조정 플레이트 체결. 후자는 챔버 턱(하우징 보어 → 챔버
      // 보어로 넓어지는 고리면)에 뚫는다 — 스프링 고정측이 앉는 유일한 면이다.
      translate([0,0,h]) rotate([-90,0,0]) for (i=[0:5]) rotate([0,0,60*i])
        translate([(bore+8)/2, 0, cb[1]/2+sb_ext-13]) cylinder(h=14, d=4.2);
      translate([0,0,h]) rotate([-90,0,0]) for (i=[0:3]) rotate([0,0,90*i+45])
        translate([(cb[0]+bore)/4, 0, cb[1]/2-11]) cylinder(h=12, d=4.2);
    }
    // 허리 속 비우기 — 배선이 지나고 무게가 빠진다
    translate([0,0,up ? ca[1]*0.5 : za+ca[1]*0.5])
      cylinder(h=abs(h)+cb[0]*0.3, d1=nk1-2*wall, d2=nk2-2*wall);
    // 옆면 경량화 포켓
    for (sx=[-1,1]) translate([sx*(nk1/2-1), 0, (up?ca[1]:0)+ (h-(up?ca[1]:0))*0.55])
      rotate([0,90,0]) pocket(abs(h)*0.42, nk2*0.52, 10);
  }
}

// ── S1 어깨 소켓 (링크1) ─────────────────────────────────────────
// J1 하우징(Z, 아래·샤프트는 베이스로 내려감)과 J2 하우징(Y, 위)을 함께 문다.
// 특허의 dual socket joint 46 + short joint 18 (카운터밸런스 자리).
// J2 카운터밸런스가 여기 산다. 피치 보스를 +Y 로 MS2_CH_AX 만큼 늘려
// 머신드 코일 스프링을 통째로 품는다 — 어깨가 굵어지는 대신 팔 밖으로는
// 아무것도 나오지 않는다. 예전 REV 3 은 여기에 캠·앵커 창을 뚫었는데,
// 스프링이 관절 안으로 들어오면서 그 창이 할 일이 없어졌다.
module s1_shoulder() {
  dual_socket("A", "A", L1, true, 10, true,
              sb_ext=ms_chax("A", MS_J2), sb_bore=ms_cham(MS_J2));
}

// ── S2 팔꿈치 (링크3) · S3 손목 (링크5) ──────────────────────────
// 롤 카트리지는 위에서 꽂는다(inv) — 샤프트가 아래 튜브로 내려가야 하기 때문이다.
module s2_elbow() {
  dual_socket("B", "B", J3_Z, false, 9, true,
              sb_ext=ms_chax("B", MS_J4), sb_bore=ms_cham(MS_J4));
}
// 손목에는 카운터밸런스가 없다. 페이로드가 J7 축 둘레로 반경 72 mm 를
// 쓸기 때문에 피치 축 위에는 무엇도 놓을 수 없다 — 스프링을 밖에 달면
// 71 mm 튀어나와 부딪히고, 주철로 감싸면 주철이 그 자리를 차지한다.
// 특허도 카운터밸런스는 어깨 힌지(short joint 18) 하나뿐이다.
module s3_wrist() { dual_socket("C", "C", J5_Z, false, 8, true); }

// ── S4 손목 출력 + J7 롤 소켓 (링크6) ────────────────────────────
module s4_wrist_out() {
  c = cart("D");
  difference() {
    union() {
      cylinder(h=8, d=c[2]+20);
      translate([0,0,8]) cylinder(h=J7_Z-c[1]-c[10]-8+0.1, d1=c[2]+20, d2=c[9]+12);
      translate([0,0,J7_Z-c[1]-c[10]]) cylinder(h=c[10]+c[1]*0.35, d=c[0]+14);
    }
    translate([0,0,-1]) cylinder(h=10, d=c[3]+2);
    for (i=[0:3]) rotate([0,0,90*i])
      translate([(c[2]+11)/2, 0, -1]) cylinder(h=11, d=4.2);
    translate([0,0,J7_Z-c[1]]) socket_bore("D", 30);
  }
}

// ── 베이스 ───────────────────────────────────────────────────────
// B1 마운트 플레이트 — 3점 키네마틱. 리그를 옮겨도 원점이 돌아온다.
module b1_mount_plate() {
  difference() {
    union() {
      cylinder(h=10, d=220);
      cylinder(h=26, d=cart("A")[2]+42);
      for (i=[0:2]) rotate([0,0,120*i+60])                 // 보강 리브
        translate([0,-5,0]) cube([104, 10, 20]);
    }
    translate([0,0,-1]) cylinder(h=30, d=cart("A")[3]+16);  // 배선·샤프트 통로
    for (i=[0:2]) rotate([0,0,120*i]) translate([92,0,-1])
      cylinder(h=12, d=13);                                // 스탠드 고정 볼트
    for (i=[0:5]) rotate([0,0,60*i]) translate([(cart("A")[2]+30)/2,0,-1])
      cylinder(h=28, d=4.2);                               // B3 어댑터 체결
    difference() {                                         // 살빼기 링
      translate([0,0,6]) cylinder(h=6, d=200);
      translate([0,0,5]) cylinder(h=8, d=cart("A")[2]+54);
      for (i=[0:2]) rotate([0,0,120*i+60]) translate([0,-8,5]) cube([104, 16, 8]);
    }
  }
}
// B2 키네마틱 시트 (V 그루브 · ×3)
module b2_kinematic_seat() {
  difference() {
    translate([-13,-11,0]) cube([26,22,10]);
    translate([0,0,11]) rotate([0,90,0]) cylinder(h=30, d=15, center=true);
    for (sx=[-1,1]) translate([sx*9,0,-1]) cylinder(h=12, d=4.2);
  }
}
// B3 J1 샤프트 어댑터 — 베이스와 J1 샤프트를 잇는다
module b3_j1_adapter() {
  c = cart("A");
  difference() {
    union() { cylinder(h=9, d=c[2]+30); cylinder(h=20, d=c[3]+10); }
    translate([0,0,-1]) cylinder(h=24, d=c[3]-4);
    for (i=[0:5]) rotate([0,0,60*i]) translate([(c[2]+30)/2-6,0,-1])
      cylinder(h=11, d=4.2);
  }
}

// ── A1/A2 피치 출력 요크 ─────────────────────────────────────────
// 피치 카트리지의 샤프트는 Y 축으로 나오는데 다음 튜브는 Z 로 가야 한다.
// 그 사이를 잇는 단일 전단(single shear) 요크다 — FaroArm 도 같은 방식이고,
// 이것이 관절 강성의 실질 상한을 만든다(카트리지가 아니라 이 요크가 휜다).
module pitch_yoke(s, d_tube, reach) {
  c = cart(s); t = 14; hy = -(c[1]/2 + t);
  hub_d = c[2] + 30; boss_d = d_tube + 14; pw = d_tube*0.70; pt = 12;
  difference() {
    union() {
      translate([0, hy, 0]) rotate([-90,0,0]) cylinder(h=t, d=hub_d);
      translate([0, 0, reach-10]) cylinder(h=10, d=boss_d);
      hull() {                                     // 단일 전단 판 하나
        translate([-pw/2, hy+t/2-pt/2, -13]) cube([pw, pt, 26]);
        translate([-pw/2, -pt/2, reach-14]) cube([pw, pt, 14]);
      }
    }
    translate([0, hy-1, 0]) rotate([-90,0,0]) cylinder(h=t+2, d=c[3]+2);
    for (i=[0:5]) rotate([0,0,60*i]) translate([(c[2]+20)/2, hy-1, 0])
      rotate([-90,0,0]) cylinder(h=t+2, d=4.2);
    translate([0,0,reach-11]) cylinder(h=12, d=d_tube*0.62);
    for (i=[0:3]) rotate([0,0,90*i]) translate([(d_tube+7)/2, 0, reach-5])
      rotate([0,90,0]) cylinder(h=16, d=4.2, center=true);
  }
}
module a1_pitch_yoke_j2() { pitch_yoke("A", D2, A1_REACH); }
module a2_pitch_yoke_j4() { pitch_yoke("B", D3, A2_REACH); }
