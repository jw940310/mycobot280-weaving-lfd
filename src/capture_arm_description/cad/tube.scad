// CFRP 튜브 + 자기잠금 테이퍼 슬리브
//
// 특허: "Extensions tubes (aluminum or composite) receive the cartridge housing,
// with threaded sleeves providing final mechanical attachment ... via
// complimentary tapered male and female interconnections." 테이퍼가 자기잠금
// 이라 진동에 풀리지 않고, 무엇보다 분해·조립을 해도 같은 자리에 앉는다.
//
// FARO 링크 비율(L3/L2 = 1.059)은 계승하되 튜브경 비율(0.111)은 버렸다 —
// 위빙 대역 21 Hz 가 단면을 정하기 때문에 Ø85/Ø75 로 키웠다.
//
// 튜브는 양 끝에서 카트리지 *샤프트* 에 물린다 (소켓 조인트가 하우징을 문다).
include <cartridge.scad>

// 슬리브: 아래는 튜브를 끼우는 소켓, 위는 카트리지 샤프트를 무는 테이퍼.
module tube_sleeve(s, d_tube, h=30) {
  c = cart(s); wall = 6;
  difference() {
    union() {
      cylinder(h=h*0.55, d=d_tube+2*wall);
      translate([0,0,h*0.55])
        cylinder(h=h*0.45, d1=d_tube+2*wall, d2=max(c[2]+16, d_tube*0.72));
      translate([0,0,h]) taper_sleeve(14, max(c[2]+16, d_tube*0.72));
    }
    translate([0,0,-0.01]) cylinder(h=h*0.62, d=d_tube+0.12);   // 튜브 접착 소켓
    translate([0,0,h*0.62-0.01]) cylinder(h=h+16, d=c[2]+2);    // 샤프트 물림
    translate([0,0,-1]) cylinder(h=h+18, d=c[3]-4);             // 배선 통로
    for (i=[0:3]) rotate([0,0,90*i]) translate([(d_tube+wall)/2, 0, h*0.3])
      rotate([0,90,0]) cylinder(h=2*wall+2, d=4.2, center=true);
  }
}

// 튜브 자유장 = 축간거리 − 양 끝 슬리브가 먹는 길이
UP_SL = 30; FO_SL = 26;
function up_tube_len() = (L2 - J3_Z) - cart("A")[1] - UP_SL - 18;
function fo_tube_len() = (L3 - J5_Z) - cart("B")[1] - FO_SL - 16;

module t1_upper_tube()      { tube(up_tube_len(), D2, D2-2*T2); }
module t2_upper_sleeve()    { tube_sleeve("A", D2, UP_SL); }
module t3_upper_sleeve_top(){ tube_sleeve("B", D2, UP_SL); }
module t4_fore_tube()       { tube(fo_tube_len(), D3, D3-2*T3); }
module t5_fore_sleeve()     { tube_sleeve("B", D3, FO_SL); }
module t6_fore_sleeve_top() { tube_sleeve("C", D3, FO_SL); }
