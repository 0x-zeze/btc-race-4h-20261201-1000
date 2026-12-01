"""Compact embedded dev-window series (zlib + base85) for runtime DP planning."""

import base64
import zlib

DEV_BAR0_T = 1796032860000
DEV_BAR0_OPEN = 5921084471
DEV_BAR0_CLOSE = 5920720314

_DEV_PAYLOAD_B85 = (
    "c-n2836d+jtwc9eiXb?1Z(jV*lVC}G?H_)=-7S@>NDPU@K#fz&s-;DL>Z+@)r;q3{p6F#nsn70uuRiV6zV>=*pGSX;61#F~oHCw0"
    "cI7jl7_GHF^-J{K&(misyKUZBE9!V^8GG$#&APk({M0e(8u8R<wd?k0*3n0KKCPX#r+!&uhTix@i&b}dLT~7=87Ibk^mjS^)bqqD"
    "WA6Rv$$gBYOU_y~xa1Qn8h4np%%vBq{?%^U)=KL>y|kxw-MlpkLEGDV^y>Gt!=roYMrUXnea%tI!~aHjQEN(MtB)<Qe8!kZPYi8H"
    "64+5I>ljBjYZ6wg65P{f<3Fz}c3;cCwZ<kpa&5l<C(7tO^h=er&e6`+nOi@3uSy*y1<viBUV1;;wN`s})r!U`<w(w_OC2quXr;(R"
    "%GMo=1am5ntrD+f({`*``lD@(IiI>m(PN+3r=9++s>f7>9U(>Y+eiD}70sTi-C5;D%0_j&`4Y)UOKNDjjeZu(m6D2HsjbyO$z${I"
    "Ii)iFUFXpQ9~sK7qsmxhJj?HIG%8iKApv|&YehPfF;(4HHW|?@bLp!t^m4WguCrp<&spu+veUyVF-hH_=o1oGol@&5dM?WeS))wo"
    "GqjM?8>-r<MSAUXuzneaOhdaLqtDu<vAHdW^31Y#>)47E=Ur@s^&EK;S88FB#^RU4jxiJ2gWj3DtikPTt!4W;aw3_v7AWzSqr1(~"
    "q~U7I?_C?3SOBZuGvr%O9Y>FoAxw!@!fNG6Ew(?&;>4q!MCT2?zV%a1qZ?s!XBI1PZ|z&2p@kP&ZX0vS6P~6&B#~!StcJf&=}3Ey"
    "8llUYmfdZz!V>hP`^yRiAzjaqHOYYW`q+I24y(H$Ln-Ol30hzEVuY6Vq<>){4d0W`t*+a*F5{Nt)*_>q^h%vth^{L(PCZOd4M}Vl"
    "SrcAf&(`{J9J%0_l53X`E1M485@-BONn`PfHrLTcL897UFS(*+!xH!$ELKR_wOc$8$O0;ac-oW<ul3C;cdLu#?p17oA3>&cGM^<o"
    ")B=0xL$Y2yT2d{KZh)KjCLzq>546o^FxILECqT#!1X=ba$w(M?_)+BHa|1?m3&N!u-45mR6mBJdS?oNfoT;p*)!l~71w7VbPLpA!"
    "!$>Duwj5^%%Fr$Jo8-S2uB5%|A9;91fif~sU4A}{TT<_mT=dG4TL929Q7xS?GR`p!$}Iv9TzX`;U;?y3!!o39i;|%ZeOeM}Rl1c("
    "1^Uu;2p6$k$wL|?TxjQpyP^+hd)h=RthQ=N6*<Y4)|Nzs*QKz-GKB;(=PF5ez+3(^D*!uXwWryc*S5OldU9-8kW33z3HF+oD(#<Y"
    "2}_VwK>IlYM+7YWx9J$63zkHvJrJ^<T?sJl0a5K|ZOZic=)|(I6`6|G7}%$PMn>NS$Ff-IS7ApHMGjfEykDLvm`Pt-!>%>-5Cz2+"
    "#da;!mp(D?G7a>7u>skv{6v@}1fTL*tXU9LL9e3^N)@tkHYP~aQ`(W7gp0Uo73vXL6>t@;unk4(gG(yLj0PZU(Lw>%1!72*yGV5Q"
    "6CvfXK^?(JU_AmLIDj1~?9Z}NA=i@Pgag7mIg?|e3~%ReOW<LV$>m!&all1Kn)(6#1z&y2NUDg00t=fKib^{QYJyPAN5rPUL*$C`"
    "1(|XOE4dx8P_-DzKo};-z%=Av3%@`y3RDWItlsimGv=O%fQY(@B$6B0QRFWI1`G(8>M#Nk8oUD27Q_}uLJ^7qj<YBMmy|1|$^49@"
    "viG^uXtjY*0G4CuogsUuj<GS<vdO~M3~duJBAH#}x&#J=$;vefr_JFWR~8r2?W$359Yt(-n`B`2quYTKa6z#?3`D}6!fpvm+ntI!"
    "t3Vib7XnS}M(PY=XVsboyNd7%hYC*(pO(OogCvaUR6JIe$`et(tX&q^Sspa*Oj)M9NX!wjz#X)tzV{h$7cES0Dm?WqYvc;Kgm6`Q"
    "mE`6BP%QBUfsIrFauO4@THI;t6~GhPxZ#8q>SZP=e}Ih0{6)RMLOB-3LUd9@l&vT(0M}wt+SFq)gEf^6BXL=>gdwaEn!uR1)HUHP"
    "lJ1(=fTRnhmI%cHwVca$&~}*+M$x{58w-0oW<*3R3X-QQcqbzf*XEv~cqoC_ZiXT!P?#ey333XyW88x{kEUBUAW?2=x+TJ)wTp@h"
    "kVGVPvB;Q7fw;1%iL6zS+aS^Pz>^eN37*f~a;gdI)#Gesif#=ph`C7I;+V2>gE-`EnE+3aL6<M|ski0+1)VfSE#(kf{{e@JJw!Vh"
    "$O-6!v?Y1qLXw(Dn4%AyOCeFNI~}`^J|nT>6_uZoGzOuai(f)iWUwNQ+YwvbPLf+l!4y=E3<-{b1^Q!x*U1k00gfflC2eVYrYSO5"
    "`7U6J?RI#KHjH)2P?NS1z=TC|E`=CkPA|m1Mp7|^Z~|>n$Y$*|@K;O?d@;*EB6Q%a^eWx~9aMBE_>`<gL7do<d>@_4&OuW#2x&wH"
    "GbJLEqvpHF5e5`m^h0{VHFOISvZ|YJ9t={0&lA((b-C*{8yiG9eNt&3$xaaKuv%z<Nr(ucvIr1X=8zmmJ_z_|O#w9!;~fEq0o2I%"
    "bT`os$99>gp%Y$&56Zz5{y=BJo@vprzM#v*d=W3XydY2NgV)Kb2E0`_QtUH?DCP=M#0dr~mzb3yVIXD+aE%7QO~*_5Xz+@ZZ<0FE"
    "NpVP*cj#ipN|M!NY%<Yd{O!f=1<IPli$wEqk$V9<#!5mFERTSc^ai6;%u+}#CP@MkDX)`!!P!K~Cif&-6%?<SO|oU?Q0&Z|%&)UE"
    "X8{r>$s;&@Ff?+B2FVpJjC6J<eA{q~W;zCjS|K(7xuPq)-3F%=oH(o<nL3aJ>FI)=L=w@N#8;^uC)6UzqhJ<b+-hEdq*o)or#h9F"
    "Ee;#0)ONyml1hOBh0IDm?UWE_3};XRZxk+{GyWE%JmyQPDCQ)B>ReS@bx@o(NcJq4fDFk73tDPa9b_8dijo~3OgO_bgqlvh1>s^a"
    "&=@Cy$~oq7NkHC+^U3qtF{aq12N76oV509w+8Hid*kf1oUjbz$Z6TMNFicUZPM#xFopJ+=L!4-$ajC^63ZcHdRz7?%ZGtAtk^LWs"
    "@Z!1(CN304-*OnMNHjob4Etr-PCv9>MJ9RY1a_1k3jE}yave0R)kwhGOi2zX2?7n2N_01+bLOF1XF&?)Zc?q74#Zgas~Ch)9bC+k"
    "pQU=CA~VQ95FvpnOn@TCWgMaceqRBi2kuLS2p29{O;VN^j{6I*TS?%tHWyB$L&`p&wLYP>H0m=VyeE@PU<>e2?iXf#X28gLz!M;B"
    "R8ue~DU`%cDxg{-_%m!s5yvTmh#bLN@Y1swMEFMPjY8PY{7*DO1eF@mbUs$7CSb%iQboK8WN9@7q7NB4buk&<A`O?um2FfrEL#8x"
    "(xt0fuAQA^!C)06<a$MXP*~IKY2<}uU`tY$6DhmVMr3u}^rB`lN9Hz2C>4fJAz2t~S!Oa_Bgh<Xxt;;<$H(=;l!kR7OlM1qizk|+"
    "kxk0Ehxcg*gPK;tmE1!Hw@i5i*^U;HA~g=NZdhC?PR2ikR5_naRaw3lS#BK<lz{$2hfjA|Oy26ar&UOJ;;&1ed4vwG9V)@!B5U$m"
    "_T_90mM8YQhGQ35X|olI#%LRg(uWeIa#IR<q9d+eR1;clU6F)(f{>-SAVc15G7VN54n!vujP$@Jf5Xkh?#))EtRc3Mg*j1K7x`q9"
    "<z|AIkzz-po{R;15+vEZ#cIWSkQEzt4B13dN=8#T0t%W4BUQQ=wGGL;lEx_%I-Z(Hi=epRDL^F0bKJs}<OrK0pAa3F0G?#wSw<1#"
    "HEOyRAZiVD+|5BvwzI2?vlMsDu%{qGx|>**IR0MA#QRWG!ywH$oV~h6E2uoKk0~2da3cvS=jQgkVP%i(PvL_EVO7^)8r+7+L|j5$"
    "V!-`C7!~}?iG*J=9x`=7E6i__tMR}tUTTLEFwb!QuY3ixqxy5JNrG`eo=mPghD(~$)(<<EBCTLqkeQ^&fJ;R(Am`Q6+AZ)b08~Cc"
    ";7iIg!qV6E3tt(4#<0q?D|AQY8d{@2D7_YnGoc*sAz9elB~!eDK%tG-EIC1$sg6=JR&p6hiIJ7iqNN)sP%hJ5QP%#53M{IsLh%Xb"
    "QtXF>0gjFIT$`efZ-y(3MfOU>n%RO7hsaLq4ERBF7SCNUWbw5kYoy$=ps55b%E3Zo#UBu+Dc_&nFbvwFvr0*NQz#bBc4*Mh1xm<d"
    "+tQqp<Uv(=i>irHQ${&<*g*+X8Yiv^%8PRsf=Ni0n-syt1ga}o23-JiHATJRY?tgAas}2MTSRlI4xz|9w9b0W1*A@bFG4-8iSf(8"
    "{K=DzUCP*G1IKl^O079u^;|G2;kM9#OvZHv<f{N?tP{Z!qAB(nWUCmO99ytd=rTy5;r#xfW9ps_o~nF?&W5zI`B~{j7#KeSfSrLs"
    "uy@Q3w9L#Sm#?6Bp-1b9%fL^$Xp#krnRKXTP=?E@rc!;<1c9|X84F)({siU(J&-eVPd$tlfusUQCOs2X?BvJP$O(p!6{-osVkZ)M"
    "Je~m4CyB)Q+jfz(^Q$PH%*>UsQ61t%dlo<?dJYvO!I=aJkib<V-BG^bI-=r@mZwNgIf7!<M5&|(f$O-8S<R3)6s1!jB*_h`x0`~j"
    "3uq9T3NISOXu%E^M#TpKE;DBI1@#k}b{E2VM&A~rI64ro&z$1QxDt(kT~CZaY(#=}^+nbgq{XrTSs~R1q^*ZZEgd!l8*d^zGAnmY"
    "+_aHPLtG^-5=U8{7~~|WP+&t09d@D{O_y(<tl}AYN&j(60eMOFy8cQhL1qUVG*fJ@rIQ{`_iaA78`Vhn)~JS5-s}g~5Yv^MNjSz{"
    "wOiumCicXm`?aiZ%J*Hb3JRaLK9ZE~zDc<EARB2nv!-6Gy$faGjHX`{sA;s2*T~7JdurL?d^z<%5d|ObJDWHPt$n!&n#?T_n1n61"
    "4%;HY29Z^cE@Yy2N9CMb449L+4%AR&X*iV#N`uvoq^%e#p*oIN7{TzS#x`c+ohy<hkc@922RRVYNU?~z#2^WS2kEB(q2Qeqz8jF}"
    "+BzL5iufOy3=J7!tC)z1xiSWWsBpSv3RN?`$7O0302kdUks?ulpgJhP5$*NSb?~9$z7MtYy<C|-PB5wTche3Dqd3(+df$~9C4l2N"
    "^IYT+Ff2hHW&{5wXm;`<F+ZUx>A5tfr<UwG1*SWp0pyjEten{$y)oRVfW`(DKoMSHlMq}R6^?G2Y!wi8tGLt7d+>9r&4S5H&6E#-"
    "R3yvOWjK1G&SS()&7;K52jNnF-$6gEEu60ixc$P1rB}E=MOi2jyiqjc!9MW$3ez{>2>S%r&!K;!SRe&dqvN1{E*~sZ*$ZXcLq;Y)"
    "oV~bvCWLXdP&q<z;xDV>1&V9ajW_v?fWkbI29KWATnPp{jKzy)U(i$qT!a+?8z@TG6h{Qm12mvdMXO4Z+SzC=02amBpl2n=n3U}Z"
    "6mr>yB&3oBpmt~(!j@~;^>zJrxp>mKZ_XsCr-Z3ua}K72LqtX)w83%7nrCE;EecrEjVt<t-Ezml6{&c<Qnlh1=n;e1&<2@TA>Gh3"
    ">3~S{6HDyW;#LAjHM^p|N%Fe4>n{3OCF7JeC>K~DMFH^WO(~0{F1E9DN2SNEt&9Wn(qgc2m?JV=in-0TB3B6I0_9AXZD`KA*GAOZ"
    "uDMeyBT;czTA<#Qxpt~ug@-D(50^Kz398OSlI_-;_*i!A6)|0*APdGhmDeiDlMOSwpbT#jJ@jzupRjFkBxqBNa-05wE?a0jG`hBS"
    "0OvBBv{F9&RG7=&zrrOYU(!5sDwiGE-Jl}kDA?&VE89M_Y>4hOp9G17N8MbM5hw0iFriY$QH2Jl(1(#b(|y6*ihF}fNA;Y+NQm>|"
    "Ns>!BV<hrWF<mxnc_A=Hc_v&4DfB%|qA-PQvbtXyw9%@ov-SzfG494vVRVsy(Efj53}q#`HFK9M+iKkyqK%~V3z)qP$w|zn$_201"
    "9%<gtQ(rS1%pX(kY+Ij3h$2)oxX@^D(2k*_$C4HGvr!;zURxt5UWLi^{4PMexVNdyr14pR6mfEy1zbQrdOSq2wi7|>0M+!CnTq99"
    "_!KiFx)h^lC#bug+u3I)c{_FiKYA}BG<E$lo!SZ`UG>vK#r37qs-z7~2(-#bU~oM`ag*x0%MY8f{D<t!tu95Eg%*jeevk}YLBXRj"
    "l}7Mjb#V)(#A6sRO<Vf=jzpqGt~u*UlsxGm8)3R>tn9>oK(f0XTLlzkeqM%F<Ea<%Wy%~fK5d1Vc;qP5KPK!&n3O4;Jk6hrX;T&q"
    "FVsapWFUTlrmJ++p};$(Z`*DDMMz6_P<(f%n3e98Ayir{n><eL2{j=KNOLHgQrfc14vE)$(px=iMe?|1(ym7fAA~f5&2iIlm!*nZ"
    "kuHJ<Ymjd-Xi%JBy15sW{5-cryOXHj@o%WwVK)+eIZmP*lRIHraw^jh2VKbji>bMYt!JS;(IOk9B*Bc-py5LcL!9OgG*xPki-l6K"
    "m~7kWiasOvQLxF`DU`3cs=pTn0+&Nb75rAC)NNQE#UW68B8Qc!5z`ku!x8Kl)lhN}XkiW>71L(vmuu+_BxJOTkuV6PtZU62tZF9i"
    "mEs^YrjZb>l3frcEfC9bLtVDyUvkcbVJTjd@zBO#n20Lx$`PJTJ&&j=F-_M!=#^<B;dWuzc^L%|Irnx;sgQR1<k>?by?$sg92Y#q"
    "TiK($p3a@JCT1?^Z)b5vu|hkA`N}0*xv6S#o<O=To+Z-+LBxn$U0l=<dAFc<r?PU{97|~B-gPb@Ku>Aa#j{PRmG+5}4$29I;(_cq"
    "n3fUI7&g~wTIJv_9^ml^%5aALR_*ufL`X?Jy2ECK{Z3cuQ0JoIoinXm)c#?HVo+~pDh(`h6U!_lol&mVhg}<)$u0*aXgBGmH{?uc"
    "J5DggMfKwpw{$;D?`7^7u2zHofwY9AwDbiYg|vGsI1bMPeIya;hQ-Yq_Z}LxKtxYymraQ$?%A%dZl;~+ToP%Thrg&&6bIwF?q0+*"
    "YgVxs?hwujJZWDr6DccJMwcny3HP6rOe`wdRVv*kRl!6-gMpGGQYwV`oWrD<t9BFt2Gx13u0B`*wL*FJ>8_GU<^lAOY%+`F*&8=}"
    "6^NxCqoYhOeI@}Um=EG^0##UrsN@lpF%VIliOW`{VplC)(jzIB+gKAMGz@)e17SkK<ltwBad{X-tQ6_E8?fj$Jd9z82tZ*ODRYyb"
    "BCxI_<Q;m9)v~762p~|R^|+^N8n*ek35Lv*Jlg}FMjKKOVgYvpnLbR_kjFO$KU~>YeogG84l@&qn~1?~nM-$%MoLz}tRqurnKE>j"
    "Ol%p^GkdSJVw3BQa7UukypLo6#va1Ihfk=JwEyVY;U*RB^S}S2mZeV!c0?R7L23<YUQ#{1(7f(2%#sL3j3L49w59T0kHh+xJOAos"
    "PTEZ0!Pm~HT6?R=GWqN^B5-n22hfo<8^#elv8lD>@St*!zpMUd#+5dLw=Rg@j+GtqeEz@L*6$7Ivd)tj*W$jmj_a@tYev4N%tFZT"
    "eKQx}NdiMcu+43xYp~Hfqk8X6+xSLNSNR~@Yrf(49Y|%SIEMi+vv%iEZ(nUdrR3c%+TBsq%T46f3;~IF%K-#Cu*tz>ME~yZ4w{x6"
    ")mZ$dq;s8|>|-jyU@4CXuYjz=V`G(&nN3o1QcvaS--F#!CNgVtcicJ_rec0Hpv)6RAfzxxhL1BVu@_g{yQea|vTTaKYA8LN_uTPN"
    "Q1Q5^cqg`%d5v5(ZgdBF8Du<fZ-Huo4PT^ZU|)C8^J2WKCtBG2DgQ9kay%90yF{l*fPiG957}mm@68Vrh0L2UM$G_3PL0x>DNZ3="
    "h8tJgL}4&~kSa>io@9_qQO_2Cd_~KI;@gYXdXxpk8;!N!?)!FOkn4by5-pjS&Q5CeTp7&(xqvK*hB$ql@tWW0$=~m^r7&c>V)gH^"
    "WoITOy+jm#mfW*EIcEy!==QI_Fsrxwe9C|QFDO7!O_d>d%$;FKBe4_1J166cGJ{htsd$)OfaP*ERfFXL&1&t*i^K5);=kP^rKMpH"
    "1YJBzBzjPDxq8$wb);0BQlz7?um67bvM0%oa+I8E1&Qmb)KM6Tv6m>q^Begc?LlFtM}SE77+EPMah-tk4lmlb7g@6CYCmoVP;vEa"
    "h!Dh7h1MHm8HFaU%T1J=U96NUyL)=Y)k3!4d55kyrIEEu$@)8Uh)R}4;X7@Ux?t&xq>>ql$Med1Y-?Gi23#G*Dm?&3KX<r-BlFui"
    "MtUemH_?Q)ax9kyNTJmycPXCe!@501y_nVMk6fh;Pf$^?X*c&}ezMa{r2w(edYhhAHDxF?mr3ODPilwMti-a~xN+b(yK~qen3^&x"
    "A;vf1Q-p6Zg~QxW^Wly>C^3?qiU5-A5USgGwN1s>wF}nQ_ylQQc(=uq6Os<c696LYh1n>Q6$z!BEXk7&GJJUYcKNM%{*!1Zvq`I`"
    "j!*sbcp@KKSdBdO808h9FP2kmo%ss`xxBZ<g*TUryO?1s%QDDF&OApclt-Qg1>wUXv>&R`0-zlv>trsOUkXfNRGZA+ov=bRTrY?F"
    "+tMdpU~&rzaZIz@beRwJu*F{fJVjWCvpXG_X|^BE@e|%+Al=79B&nM7A5w;GGGrywqm3f2#AO$~De&oHpvdF$&XS7fqUmp$kyhq#"
    "WeJoHr-LkwY-b?$0!h?oMP%Fz2{80fm}3&VD8+M2m1slkY;=r#`oi_WmLtD|Dp+%=wB?vJ)5=&$>5hvXu1l3nk+S<>fGotLQ*lqo"
    "0KJN?9;}^AUghDPx$A9i@9h4GWJezLfk8B?7<Wpcf<40V_07P8L=vgCoZ36hXKF;(T5<0>>1|EA>7Ka9#3q@}&c-kfLw;0T4Co%;"
    "WhB`|u2Q;m7DHi&^j#ly+q!aK$|YPXt*~z@XE$~**jYWcKnXOL%Amvgaf`*2MaB(U$yW*-wul?uDxS4c63x}2V47un#2H5Bpj#B_"
    "NLUr<iTH>9oa;5c-J=u2vF<r%ndHhz{}!1?BOXYojAv%of@zt52I$<wSM+1_K6`a%zqO6!^rrapy|%y9GMFJw-vu|x2V*5|W>jjM"
    "$1pYT@g?zrokzu7bu|hMCI^V1qRKNHJ&em{wand_%L9q2?=0J;L&wDdyt?N^7$+Fs^;M=vzGqViCBG3h*7OdW664Mvsw?|rBz<K&"
    "Q&=)~f(ccIjMVM2OAniQ{AbqlV`+?jiUDTXTJ$OnMy6*W!02SO%q=mOGbsbnX%;?v){n{9uYkqTdorAP50X*qJlpfWF4zg%oF;PG"
    "&A#v*7L(C1(xDfizRE>Co2^XCr!Ew)<NO&EqqpkP1qlcgz5bYI`3{9Sd+y|Njd}8V^C}Jyx+y=d|7S8O-x+Dv?sW+DJgYP?n$!`|"
    "&E7I5C(6EN#k?c*hY_G3b)_Y(T~mF&zO}MfinA6QI71(ow{8xceMBpx|25fTBA{HVu}z<#ni+yOGjhr6sC!t;1fX{F$9J^qFfl<Z"
    "e3t&s`P>|nIc1;mAUXF?r_@8F=ipY{Kuk#Rghyr3jfRPb#YkGG>)(Q6vj5|xN!i(~_Jbgg4yGpc-~>;Z5lmAwAO}?-M9X>f%8uPy"
    "Il7fG?`P*6X84z!D)C;Uzlh81=|fn6$8bRI2glTky&3YlIsVCz<;Equvvm2Ltdv&Y41qzI)EJjJ8LyPsim{u4%{;{6xgVy41djU>"
    "$fLx-O<eM^jCL*!2GdFouj^;8oFnrL?DRw#2OL+XsnWJbp%f)%e-n(3u^0?E>N2xmo#)-E*&zdoltVij|4e6o(Er@Z9Z8}c*xUx+"
    "gi{|#@OUOUWKHpPst{=j%uY1}#QUbuv6Qb1#CT`G7%Y=@g2-eCKBRRxPkU3mMZC{Mi*XV+KzwXX+{wq(vKY}BtIN{65_RhNcZ}%J"
    "WIcKE4I)!0wY%pVgq!X2wbkW|cWS8837Z~>^SlrPSw6;K({g*5rpt9t3aBef6eCaM`LLmO=2AC3ht_Y3n<0aas|N%)<iV_#h@MYw"
    "?CFkYS16}>NSa8gVOQE$cOWPm0L)@9R;>)B`BVib%iMGAYi06V-_$7Z5AB8{OS-;94!}i{Sf*y3rZq-T-JFc-t|xMIZ=fXPeHbep"
    "mtij-ExNF?s+-V49YO|EC>|(R<e*o!E*YXn?fp%$<!@r$0N=|xD97b7R@yF)oX0ILPP}|G(03R|iyF4y67;-ZFQmAaQIVl*kKb?C"
    "YqVd2QRHC=AGvgJmQ*Mfi6-4+&?wZU#T*TIr)#{=9!5^+>G0`+4x!`ZFO{cvfr{qq{QQ;CE#`|Ralmp^SPECDDNOG_7{jwYNw3HV"
    "TgsuBe8+PouGM%1#+fnU*c0Z=wzU6A%HNTeFV}1|1r()_A@yJ~1W$dw)p~Jg`@7JdF&MCQjCKoUG{=MD|JpBoDjqht(<$XQmm<xD"
    "yYN9lb0pDY(40!j^pPQ<Bw3eKoEgnr>#WN%j!zPoaiy*F5!>}Scvj3*IemAt4LH(09#OM_$pzLJF6XhaV=>8`8D;iapk^qi?d|zW"
    "#v!QJ6UZ6JB8-O*YP%xL0f#L7E2wU|+cYRz4&awXjkq)Ul_$@~@(he9l-o@T90fD3_uzkcHV+(cnVX$RE-&hTQrH6I;a=)?2a@52"
    "6HWsP<N;nH49%)a)I25<J~Y7m(q7BcI=aa+ksY3)Dv2~Zg?zFJdN_qew`qCqfa5<Nj%(XV1P6DFa{Q7F12V98io}JgktW8mQ3EYB"
    "Ch?u~MQ+wjdSO1N?o(G-MHVSYJNKpAOSDU5j>h5Jd@UZggC35*BO#T1SX$wW2q3b`czlWu_DX(K;e;FpB07qa;OF``tAg4J)<I0B"
    "kNjcEZPMZ^&T|E)a9jq!n2)+{L=%{=W+*?d1!o&M{|tL?KC(u)&H%&_r{y`=@GNjrs1n&xOXQQMyom_kAF<~b1tOzMxzib9I+kOd"
    "r_`@EGx}Kmt;7*=nS=VxUKDITD_bqn=&9UOQ09Jvd_<@dF9T|Ia#9^4FtRo*BE-10sQkJ0NZNaE?m8Tk-#Lo^stK-prJbK5)I%xx"
    "i~W<+oP>W-lZz;UJnu=g#=QCv2q>P?<RvN3DTqteZbjHcVy!zq;8~f%AwCM%bibO<Y5y5{u+@8pJ3|>gv;0lV<4h$7$&yWs;qI$4"
    "x}CBki7K3IVZ19*nA5T2H^h*7$gzc6*Cn=aps)VhykJiHPa;CmW+n5u+ZtfZzB2~j%kE5p<y+RD4o*@O>L~pVgUlZPYJ`d98|C<V"
    "1f<wqMb6RIU-HX$qBzzAc=LXPMr3JHJKa94RUMu@?mqqw0^}f<gC!#$E5AYEoSVRI+LQDQXOH^N`Z(g#`nNnkJcoj=*4y;pRARV6"
    "JhNys$GRgI*}V5BmG8GN-RFBsTrp!-msyl~O-=F81bUq6K~X}}`KG$rmN)e+S<MTo7g`Ai!O0x1vcAE4kp7a%wB=Gv<HQ{UzS)8C"
    "AUnLTob$iF!nfGmFs!(WP5l@Wfq8HgYUVd{G}HafL6nenWZgsgf7amSFx@VswADlCbU??+`zb`Wd(xQhWBmcgc5u>jNZfQup{-7="
    "|JQ^_ygbUz$9-78@Z}8oRTbTP_+UCd-YIxyo`MqtK0ok|Ev&4-43a;F+{7vNzev_RbI-(N+6=|+FGw*#<sby(1ULDrhRCyOlvuJi"
    ";O{>WU{b%1OlK=)O{O**C*-#a7iVU>BYe1#8lHnPX-!TC(iHjThYLFRZH5#M$JQ5*`9h7n>c-u<E&tO>svOSMBfmp~a3!|O`I_5q"
    "HdQ=3dm=8(iE{PZZQXo<!`mxfp6Jb^Yqy&mKH%~{1aPq3OI~-4m$!{_D+7%|r5yD-=RfPs7#=z9V~CO39@iJ`3A*7!5l^4sb==DP"
    "egE<4mHT((hem$Jg=3i+FMi^`mpSw9KD_g_vkQ`Z!cU=h%vH^6%SxATckW_&DZ$O}MBc;C`@Ehd+w(Q_2ks>!*XXURyYlygaQw%F"
    "3y)y|AF?hBl)t)f)9&A4FMsI%`yOE#1pC_g%)AAvl{AQ|zKnmC-)T?3^3PR#Qs<Qi#eHX50`Z6<xYV9_yRR;whj;T@M)TF5_{zCI"
    "Ck48F&9F>U0rhdp@#IJKmclLzX%?slW57jr9Qo1dmx%-^^y>*&rJg%d$l0UmcS9bh_2(@VKe)eg&AV6<j39^ayHXAQx&g17E)&1!"
    "N}rlb6`c?ve0*m7HYJ`&^~CXwSf^Kf9%elF?~^%v<i5<=Ezpm@r^9!0`tVpVpCq+;v;O$oEuNGFvKArr13Zd=`#;1)%qPA(KK^gq"
    "E%jFlJ*|sEBFkbB<iSq$hP6Vzo92s!_cWhRs@5eXY$+ES*Taz2-Bef;{+fm~SOm~#T8Ha)T-&d&*^0R^U$7-#{d;lOfWwxN$Lr@+"
    "FmC>_TGCzSGt;C$_^Ta958&xm<+(^<odXYX-O`3@6GU|nQ|EcF9M{XA#z}s(yzRUusJ)-pKmn8|ed<_Pks`%?*wINvw6FI~gWT5$"
    "?SP+_YwQUFUw|5~2iXQ!swF*qUH97egUiO^i)$|XstGH$gzCK+CD-TT>8HJt-Ug=byS8h!{jPx%K37-|zpO9#rc2fP{}0IddXx2H"
    "7O}3(J{RQcwTW$smsE7U>-YZh8`s)}C*xN>$870|FVZ&SN4z_q7Xasl;o^PT$Wwj&>E8vt`b>NC_j^5-7E77->}D~~D*@ebT2A$O"
    "_Y+pRU${ZZDxoxvcNun=oWa}fvDT6Hm12EG6Mu}9w=;s&L>@2es^itoOAs=Oyax8h)_#Sv(g9}1EUdU@gp8}O1Ql<u-MjBJk8w>Y"
    "4K>ymiZj3`Vlx)&2eP}|RY`f+_2Sy*PN%ak^JO)@5ihnE`x7FlbAb~~!En2gNSWe^>%cYXLR^^3pY!#F@H*CucRX}j<3t^EQd>Yx"
    "yyy-U_?5*szni@FXfb`Vw0KQ1LjwD_G2#k61Hj7-`U~0p#{K$w+Z));Br+J*$MGPp+rH*nuG(#r{?K^dSPcxeyF+ZyGZ??vUhMAK"
    "m+-pwb*Y$lJ+|HQivAB7N*Etcn*L{99@Nu&-W(~}&W+n?HN#hqw8i8Km;bDcPt@1ym)6YJ4wh9Ru(l2vlX&>*2u=}R%pXa4ctm|~"
    "ZeY3g!Piz@l9A<vRN801(d?7{X~4;7mhaX?qGBEpS8l^P={E}01lDtdPJ4~ubMelhI(|`my=WFjv1_06xnaWV_x@RL-XW=MykO8?"
    "8n!Re$Gv~Qs1?@2{&C>>(vw$#DYWu>1}1WzTT9E^MN0>`bSaI#rT><{r1oOKjn|RDW8>-1YXXkC^Q|cKKk>^?d#MF&syC>`&r8}5"
    "C(;)FFue><cR@HR$I6oJera}jKN;`c9mK|sNtgP+K=Jj0Z0+ZDJGVQM9lXdKe{zRzD7{}(`VC93<}xd|CRtykcci`e1AFpGn&hJG"
    "zV*4Itn&uF9IL%6i}FHsu6i3~=JV5ac|~nH+P~)cCO_@QHz%~u%cjdOP8dhIU!3P<jPsI2hy40S{>Gha3@z7qX?0Cbk@_?#i*fUl"
    "&t*dE7sYRuQm&Dgq>_Bc+OywXk8g5d=2H_FP~a8J4WZW|(u_dy&wlem`(diY#?R7k-+|U+hT3b*xc4P`w>h5Dte2c#u2ZjpW#jTc"
    "jAs2Gf<`y@"
)


def decode_dev_series():
    """Decode embedded dev series -> (closes_int, opens_int, o_depths_usdc, last_cdepth_usdc)."""
    raw = zlib.decompress(base64.b85decode(_DEV_PAYLOAD_B85.encode("ascii"))).decode("ascii")
    s_dc, s_og, s_dod, s_lcd = raw.split("|")
    dc = [int(x) for x in s_dc.split(",")]
    og = [int(x) for x in s_og.split(",")]
    dod = [int(x) for x in s_dod.split(",")]

    closes = []
    acc = 0
    for x in dc:
        acc += x
        closes.append(acc)

    opens = [closes[0] + og[0]]
    for i in range(1, len(closes)):
        opens.append(closes[i - 1] + og[i])

    o_depths_usdc = []
    acc = 0
    for x in dod:
        acc += x
        o_depths_usdc.append(float(acc * 1000))

    last_cdepth_usdc = float(int(s_lcd) * 1000)
    return closes, opens, o_depths_usdc, last_cdepth_usdc
