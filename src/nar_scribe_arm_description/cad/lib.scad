// 공통 프리미티브
include <params.scad>

module tube(h, od, id, center=false) {
  difference() { cylinder(h=h, d=od, center=center);
    translate([0,0,center?0:-1]) cylinder(h=h+2, d=id, center=center); }
}

// 자기잠금 테이퍼 — 특허의 "tapered threading which is self-locking".
// 나사산 자체는 표시하지 않고 유효 테이퍼면만 만든다.
module taper_sleeve(h, d_big, ang=TAPER) {
  cylinder(h=h, d1=d_big, d2=d_big-2*h*tan(ang));
}

// 볼트 머리 (육각). 조립품에서 체결점을 보이게 하려고 넣는다.
module cap_screw(d, l) {
  cylinder(h=0.65*d, d=1.5*d, $fn=6);
  translate([0,0,-l]) cylinder(h=l+0.1, d=d);
}

// 앵귤러 콘택트 볼베어링 — 링 2개 + 볼. 프리로드 방향을 알 수 있게
// 바깥링 모따기를 한쪽만 크게 준다.
module bearing(d, D, B) {
  ballr = (D-d)/5.4;
  pcd = (D+d)/2;
  color("silver") {
    tube(B, D-FIT_GAP, D-(D-d)*0.28);               // 외륜 (보어와 갈라 놓는다)
    tube(B, d+(D-d)*0.28, d+FIT_GAP);               // 내륜 (샤프트와 갈라 놓는다)
  }
  color("#cfd3d6") for (i=[0:8])
    rotate([0,0,i*40]) translate([pcd/2,0,B/2]) sphere(r=ballr, $fn=10);
}

// 머신드 코일 스프링. C 형 단면을 트위스트 압출하면 틈이 나선을 그리며
// 벽을 관통해 — 통쇠를 깎아 만든 코일이 정확히 이 형상이다.
// 부채꼴 — 원점에서 0°~a 를 덮는다. 삼각형 하나로 자르면 a > 90° 에서 호
// 안쪽이 남는다: 꼭짓점 두 개를 잇는 직선이 부채꼴 바깥으로 빠지기 때문이다.
// J4 슬롯 135° 에서 렌더 부피가 해석보다 18 % 넘친 것이 이 자국이었다.
module wedge2d(r, a, seg=12) {
  n = max(2, ceil(a/seg));
  polygon(concat([[0,0]], [for (i=[0:n]) [r*cos(a*i/n), r*sin(a*i/n)]]));
}

module machined_spring(od=MS_OD, id=MS_ID, endh=MS_END, coilh=MS_COIL,
                       turns=MS_TURNS, slota=MS_SLOTA, posts=MS_POSTS) {
  // 리본은 원환 섹터를 twist 로 밀어 올린 것이다. 섹터가 차지하는 각도가
  // (360 − slota) 이므로 리본의 축방향 폭은 피치 × (360−slota)/360 이고,
  // 남은 slota 가 절삭 슬롯이 된다. build_cad.py 가 (t, b) 에서 slota 를
  // 역산해 넘기므로 여기서 각도를 손으로 맞출 일은 없다.
  module ring() tube(endh, od, id);
  ring();
  translate([0,0,endh])
    linear_extrude(height=coilh, twist=-360*turns, slices=ceil(turns*max(14,$fn*0.5)),
                   convexity=10)
      difference() {
        difference() { circle(d=od); circle(d=id); }
        wedge2d(od, slota);
      }
  translate([0,0,endh+coilh]) ring();
  // 락킹 포스트 — 특허대로 아래 링에 (posts−1)개(고정), 위 링에 1개(조정).
  // 조정 포스트가 소켓의 원호 슬롯 안에서 접선 나사에 밀려 와인드업을 만든다.
  for (i=[0:posts-2]) rotate([0,0,360/posts*i]) translate([(od+id)/4,0,-MS_POST_H])
    cylinder(h=MS_POST_H+0.1, d=MS_POST_D);
  translate([0,0,endh+coilh]) rotate([0,0,360/posts*(posts-1)])
    translate([(od+id)/4,0,endh-0.1]) cylinder(h=MS_POST_H+0.1, d=MS_POST_D);
}

// 경량화 포켓 — 소켓 조인트 살을 파낸다
module pocket(w, h, d, r=4) {
  hull() for (x=[-w/2+r, w/2-r], y=[-h/2+r, h/2-r])
    translate([x,y,-d/2]) cylinder(h=d, r=r);
}
