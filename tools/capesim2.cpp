// capesim2 (robes: more than one parent, each joint turned to face out; tools/robecloth.py) <in.txt> <out.f32>: the Doomcaller's cloak (tools/doomcape.py) run on Bullet with FSMP's own world settings (gravity in Skyrim units, solver, joints:
// github DaymareOn/hdtSMP64 hdtSkyrimPhysicsWorld.cpp, read for the numbers). The body's bones are moved by the preview's walk; the cloth follows.
#include "btBulletDynamicsCommon.h"
#include <cstdio>
#include <vector>
#include <cmath>
struct Rope : btTypedConstraint {   // (FSMP's stiff spring: free between two lengths, held at them)
	btTransform la, lb; float lo, hi, k, eq, old = 0;
	Rope(btRigidBody& a, btRigidBody& b, btTransform A, btTransform B, float l, float h) : btTypedConstraint(MAX_CONSTRAINT_TYPE, a, b), la(A), lb(B) { d = ((a.getWorldTransform() * la).getOrigin() - (b.getWorldTransform() * lb).getOrigin()).length(); lo = d * l, hi = d * h; }
	float d; btVector3 D() { return (m_rbA.getWorldTransform() * la).getOrigin() - (m_rbB.getWorldTransform() * lb).getOrigin(); }
	void getInfo1(btConstraintInfo1* i) override { const float l = D().length(); i->m_numConstraintRows = l < lo || l > hi; i->nub = 0; }
	void getInfo2(btConstraintInfo2* i) override { btVector3 v = D(); const float l = v.length(); v /= l; for (int j = 0; j < 3; ++j) i->m_J1linearAxis[j] = v[j], i->m_J2linearAxis[j] = -v[j];
		i->m_constraintError[0] = i->fps * i->erp * (l > hi ? l - hi : l - lo); i->m_lowerLimit[0] = l > hi ? -SIMD_INFINITY : 0; i->m_upperLimit[0] = l > hi ? 0 : SIMD_INFINITY; }
	void setParam(int, btScalar, int) override {} btScalar getParam(int, int) const override { return 0; }
};
struct World : btDiscreteDynamicsWorld { using btDiscreteDynamicsWorld::btDiscreteDynamicsWorld; void saveKinematicState(btScalar) override {} };   // (FSMP keeps the speed it gives the body's bones)
int main(int, char** v)
{
	FILE* f = fopen(v[1], "r"); int nk, nc, nl, ns, nq, nf; float dt, com, jd, ix, iy, iz;
	if (fscanf(f, "%d %d %d %d %d %d %f %f %f %f %f %f", &nk, &nc, &nl, &ns, &nq, &nf, &dt, &com, &jd, &ix, &iy, &iz) != 12) return 1;
	btDefaultCollisionConfiguration cc; btCollisionDispatcher disp(&cc); btDbvtBroadphase bp; btSequentialImpulseConstraintSolver so; World w(&disp, &bp, &so, &cc);
	w.setGravity({ 0, 0, -9.8f / 0.01425875f }); auto& si = w.getSolverInfo(); si.m_friction = 0, si.m_splitImpulse = true, si.m_splitImpulsePenetrationThreshold = -.01f, si.m_erp2 = .15f, si.m_erp = .2f, si.m_globalCfm = .001f, si.m_solverMode = SOLVER_SIMD, si.m_numIterations = 16;
	std::vector<btRigidBody*> K, B; std::vector<btCompoundShape*> KS, BS; std::vector<int> KG(nk, 1);
	struct Bn { btVector3 p; int par; float m, ld, ad, a[6], yaw; int g; }; std::vector<Bn> bn(nc);
	auto rd = [&] { float x; if (fscanf(f, "%f", &x) != 1) exit(2); return x; };
	auto tr = [&] { btMatrix3x3 m; btVector3 o; for (int i = 0; i < 3; ++i) { for (int j = 0; j < 3; ++j) m[i][j] = rd(); o[i] = rd(); } return btTransform(m, o); };
	for (auto& b : bn) { b.p = { rd(), rd(), rd() }; b.par = int(rd()); b.m = rd(), b.ld = rd(), b.ad = rd(); for (float& q : b.a) q = rd(); b.yaw = rd(), b.g = int(rd()); }
	struct Lk { int a, b; float l, h; }; std::vector<Lk> lk(nl); for (auto& q : lk) q.a = int(rd()), q.b = int(rd()), q.l = rd(), q.h = rd();
	for (int i = 0; i < nk; ++i) KS.push_back(new btCompoundShape); for (int i = 0; i < nc; ++i) BS.push_back(new btCompoundShape);
	for (int i = 0; i < ns; ++i) { int k = int(rd()); btVector3 p(rd(), rd(), rd()); KS[k]->addChildShape(btTransform(btMatrix3x3::getIdentity(), p), new btSphereShape(rd())); KG[k] = int(rd()); }
	for (int i = 0; i < nq; ++i) { int k = int(rd()); btVector3 p(rd(), rd(), rd()); BS[k]->addChildShape(btTransform(btMatrix3x3::getIdentity(), p - btVector3(0, 0, com)), new btSphereShape(1.2f)); }
	std::vector<btTransform> bind(nk); for (auto& t : bind) t = tr();
	std::vector<std::vector<btTransform>> fr(nf, std::vector<btTransform>(nk)); for (auto& a : fr) for (auto& t : a) t = tr();
	for (int i = 0; i < nk; ++i) { btRigidBody::btRigidBodyConstructionInfo ci(0, nullptr, KS[i]); auto* b = new btRigidBody(ci); b->setCollisionFlags(btCollisionObject::CF_KINEMATIC_OBJECT); b->setActivationState(DISABLE_DEACTIVATION); b->setWorldTransform(bind[i]); b->setInterpolationWorldTransform(bind[i]); w.addRigidBody(b, KG[i] == 1 ? 1 : 4, KG[i] == 1 ? 2 : 8); K.push_back(b); }
	const btTransform L(btMatrix3x3::getIdentity(), { 0, 0, com }), Li = L.inverse();
	for (auto& q : bn) { int i = int(B.size()); btRigidBody::btRigidBodyConstructionInfo ci(q.m, nullptr, BS[i], { ix, iy, iz }); ci.m_linearDamping = q.ld, ci.m_angularDamping = q.ad; auto* b = new btRigidBody(ci); btTransform t(btMatrix3x3::getIdentity(), q.p); b->setWorldTransform(t * L); b->setInterpolationWorldTransform(t * L); b->setActivationState(DISABLE_DEACTIVATION); w.addRigidBody(b, q.g == 1 ? 2 : 8, q.g == 1 ? 1 : 4); B.push_back(b);
		btRigidBody* pb = q.par < 0 ? K[-1 - q.par] : B[q.par]; btTransform pw = q.par < 0 ? bind[-1 - q.par] : btTransform(btMatrix3x3::getIdentity(), bn[q.par].p), fb = pw.inverse() * t; if (q.par >= 0) fb = Li * fb; const btTransform Yw(btQuaternion(btVector3(0, 0, 1), q.yaw));
		auto* c = new btGeneric6DofSpring2Constraint(*b, *pb, Li * Yw, fb * Yw, RO_XYZ); c->setLinearLowerLimit({ 0, 0, 0 }), c->setLinearUpperLimit({ 0, 0, 0 }); c->setAngularLowerLimit({ q.a[0], q.a[1], q.a[2] }), c->setAngularUpperLimit({ q.a[3], q.a[4], q.a[5] }); for (int j = 3; j < 6; ++j) c->enableSpring(j, true), c->setStiffness(j, 0), c->setDamping(j, jd); w.addConstraint(c, true); }
	for (auto& q : lk) w.addConstraint(new Rope(*B[q.a], *B[q.b], Li, Li, q.l, q.h), true);
	FILE* o = fopen(v[2], "wb");
	for (auto& a : fr) {
		for (int i = 0; i < nk; ++i) { btVector3 lv, av; btTransformUtil::calculateVelocity(K[i]->getWorldTransform(), a[i], dt, lv, av); K[i]->setLinearVelocity(lv), K[i]->setAngularVelocity(av); K[i]->setInterpolationLinearVelocity(lv), K[i]->setInterpolationAngularVelocity(av); }
		w.stepSimulation(dt, 0, dt);
		for (int i = 0; i < nk; ++i) K[i]->setWorldTransform(a[i]), K[i]->setInterpolationWorldTransform(a[i]);
		for (auto* b : B) { btTransform t = b->getWorldTransform() * Li; float q[12]; for (int i = 0; i < 3; ++i) { for (int j = 0; j < 3; ++j) q[i * 4 + j] = t.getBasis()[i][j]; q[i * 4 + 3] = t.getOrigin()[i]; } fwrite(q, 4, 12, o); }
	}
	fclose(o);
}
